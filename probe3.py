#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

S_OFF, S_SIZE = 0x138158, 319574
strings = data[S_OFF:S_OFF + S_SIZE]

def read_str(idx):
    if idx < 0 or idx >= len(strings):
        return None
    end = strings.find(b"\0", idx)
    if end == -1 or end - idx > 200:
        return None
    try:
        return strings[idx:end].decode("ascii")
    except Exception:
        return None

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid(idx):
    s = read_str(idx)
    return s is not None and bool(ident.match(s))

vals = list(struct.unpack_from("<93I", data, 8))
secs = []
seen = set()
for i in range(len(vals) - 1):
    off, sz = vals[i], vals[i + 1]
    if 0x17c <= off < N and 0 < sz <= N and off + sz <= N:
        if (off, sz) not in seen:
            seen.add((off, sz))
            secs.append((off, sz))

print(f"file={N} sections={len(secs)}")

T_OFF, T_STRIDE = 0x611720, 32
for k in range(3):
    raw = data[T_OFF + k * T_STRIDE:T_OFF + (k + 1) * T_STRIDE]
    print(f"td{k} raw:", raw.hex())
    print("   ints:", struct.unpack("<8i", raw))

cands = []
for off, sz in secs:
    if sz < 10000:
        continue
    for st in (8, 12, 16, 20, 24, 28, 32, 36, 40):
        n = sz // st
        if n < 100:
            continue
        ok = samples = 0
        for k in range(min(n, 200)):
            base = off + k * st
            if base + 4 > N:
                break
            idx = struct.unpack_from("<i", data, base)[0]
            samples += 1
            if valid(idx):
                ok += 1
        if samples and ok / samples > 0.9:
            cands.append((ok / samples, n, st, off, sz))

cands.sort(reverse=True)
print("candidate tables (ratio, n, stride, off, size):")
for c in cands[:20]:
    print(f"  {c[0]:.3f} n={c[1]} stride={c[2]} off={c[3]:#x} size={c[4]}")
