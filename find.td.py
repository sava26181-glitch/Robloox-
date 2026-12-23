#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)
S_OFF, S_END = 0xfe3c1, 0x1e2494
strings = data[S_OFF:S_END]

def rs(i):
    if i < 0 or i >= len(strings): return None
    e = strings.find(b"\0", i)
    if e == -1 or e - i > 200: return None
    try: return strings[i:e].decode("ascii")
    except: return None

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid(i):
    s = rs(i); return s is not None and bool(ident.match(s))

ANCHOR = 0x3e8b64   # nameIndex 29 == '<Module>'

best = None
for stride in range(20, 129, 4):
    # anchor is nameIndex of some record; try base = ANCHOR - k*stride for small k
    for k in range(0, 50):
        base = ANCHOR - k * stride
        if base < 0x1000: break
        # check record 0 has plausible name (prefer '<Module>')
        n0 = struct.unpack_from("<i", data, base)[0]
        if not valid(n0): continue
        # walk forward
        ok = 0; n = 0
        p = base
        while p + 8 <= N:
            ni = struct.unpack_from("<i", data, p)[0]
            ns = struct.unpack_from("<i", data, p + 4)[0]
            if not valid(ni): break
            n += 1; ok += 1
            p += stride
            if n > 20000: break
        if n >= 500:
            score = (n, stride, base, k)
            if best is None or n > best[0]:
                best = (n, stride, base, k)
                print(f"stride={stride} base={base:#x} recs={n} name0={rs(n0)!r}")

print("BEST:", best)

if best:
    _, stride, base, _ = best
    # find fieldStart/methodStart within record: scan 4-byte aligned offsets
    # where sequence of values is strictly increasing and within table counts
    F_COUNT, M_COUNT = 182910, 41639
    sample = [data[base + i*stride: base + (i+1)*stride] for i in range(50)]
    for fo in range(0, stride - 4, 4):
        vals = [struct.unpack_from("<i", s, fo)[0] for s in sample]
        if not all(0 <= v < F_COUNT for v in vals): continue
        if any(vals[i] > vals[i+1] for i in range(len(vals)-1)): continue
        for mo in range(0, stride - 4, 4):
            if mo == fo: continue
            v2 = [struct.unpack_from("<i", s, mo)[0] for s in sample]
            if not all(0 <= v < M_COUNT for v in v2): continue
            if any(v2[i] > v2[i+1] for i in range(len(v2)-1)): continue
            # sanity: first record's fieldStart should be 0
            if vals[0] == 0:
                print(f"fieldStart@{fo}, methodStart@{mo}")
