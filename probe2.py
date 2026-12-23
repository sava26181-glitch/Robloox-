#!/usr/bin/env python3
import struct, re, sys

path = sys.argv[1] if len(sys.argv) > 1 else "global-metadata.dat"
data = open(path, "rb").read()
N = len(data)
sanity, version = struct.unpack_from("<II", data, 0)
print(f"file={N} sanity={sanity:#x} version={version}")

# header: 93 u32 after sanity/version
vals = list(struct.unpack_from("<93I", data, 8))

# collect plausible contiguous sections from (off,size) adjacent pairs
sections = []
for i in range(len(vals) - 1):
    off, sz = vals[i], vals[i + 1]
    if 0x17c <= off < N and 0 < sz <= N and off + sz <= N:
        sections.append((i, off, sz))

def printable_ratio(buf):
    if not buf:
        return 0.0
    good = sum(1 for b in buf if 32 <= b < 127 or b in (9, 10, 13, 0))
    return good / len(buf)

# find strings blob: big, mostly printable + nulls
cands = []
for i, off, sz in sections:
    if sz < 200_000:
        continue
    r = printable_ratio(data[off:off + min(sz, 200_000)])
    nulls = data[off:off + min(sz, 200_000)].count(0)
    if r > 0.85 and nulls > 200:
        cands.append((r, nulls, i, off, sz))
cands.sort(reverse=True)
if not cands:
    print("strings blob not found"); sys.exit(1)

r, nulls, si, s_off, s_size = cands[0]
strings = data[s_off:s_off + s_size]
print(f"strings: off={s_off:#x} size={s_size} ratio={r:.3f} nulls={nulls}")

def read_str(idx):
    if idx < 0 or idx >= len(strings):
        return None
    end = strings.find(b"\0", idx)
    if end == -1 or end - idx > 200:
        return None
    try:
        s = strings[idx:end].decode("ascii")
    except Exception:
        return None
    return s

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")

def valid_ident(idx):
    s = read_str(idx)
    return s is not None and bool(ident.match(s))

# find TypeDefinition: stride s, first two int32 = name/namespace indices
strides = [12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 68, 72, 76, 80, 84, 88, 92, 96, 100, 104, 108, 112, 116, 120]
best = None
for i, off, sz in sections:
    if sz < 50_000:
        continue
    for st in strides:
        n = sz // st
        if n < 50:
            continue
        ok = 0
        samples = 0
        for k in range(min(n, 120)):
            base = off + k * st
            name_i, ns_i = struct.unpack_from("<ii", data, base)
            samples += 1
            if valid_ident(name_i) and (ns_i == 0 or valid_ident(ns_i)):
                ok += 1
        if samples and ok / samples > 0.85:
            score = (ok / samples, n, st, i, off, sz)
            if best is None or score[0] > best[0]:
                best = score

if not best:
    print("TypeDefinition not found")
    sys.exit(1)

ratio, n, stride, idx, t_off, t_size = best
print(f"typeDefs candidate: off={t_off:#x} size={t_size} stride={stride} count~{n} ratio={ratio:.3f}")

out = open("classes.txt", "w", encoding="utf-8")
for k in range(n):
    base = t_off + k * stride
    name_i, ns_i = struct.unpack_from("<ii", data, base)
    name = read_str(name_i) or "?"
    ns = read_str(ns_i) if ns_i else ""
    full = f"{ns}.{name}" if ns else name
    out.write(full + "\n")
out.close()
print(f"wrote classes.txt ({n} entries)")
