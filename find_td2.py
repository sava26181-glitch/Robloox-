#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

# strings base confirmed: '<Module>' at 0xfe3de, index 29
MODULE_POS = data.find(b"<Module>\0")
T = MODULE_POS - 29
print(f"strings base = {T:#x} (module at {MODULE_POS:#x})")

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid(i):
    s = rs(i); return s is not None and bool(ident.match(s))

# anchor hits: positions in file where int32 == 29 (index of <Module>)
packed = struct.pack("<i", 29)
hits = []
s = 0
while True:
    p = data.find(packed, s)
    if p == -1: break
    hits.append(p); s = p + 1
print(f"hits for idx 29: {len(hits)}")

best = None
for h in hits:
    # h should be the nameIndex field (offset 0) of first record
    for stride in range(72, 105, 4):
        # walk forward
        n = 0
        p = h
        while p + stride <= N and n < 20000:
            ni = struct.unpack_from("<i", data, p)[0]
            ns = struct.unpack_from("<i", data, p + 4)[0]
            if not valid(ni) or (ns != 0 and not valid(ns)):
                break
            n += 1
            p += stride
        if n >= 500:
            if best is None or n > best[0]:
                best = (n, stride, h)
                print(f"cand stride={stride} off={h:#x} recs={n} first={rs(struct.unpack_from('<i',data,h)[0])!r}")

print("BEST:", best)

if best:
    n, stride, off = best
    print(f"\nTypeDef: off={off:#x} stride={stride} count~{n}")
    for k in range(10):
        b = off + k * stride
        ni, ns = struct.unpack_from("<ii", data, b)
        print(f"  {k}: {rs(ni)!r} ns={rs(ns)!r}")
