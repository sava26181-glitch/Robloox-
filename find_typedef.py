#!/usr/bin/env python3
import struct

data = open("global-metadata.dat", "rb").read()
N = len(data)

# strings base: <Module> at 0xfe3de, idx 29
MODULE_POS = data.find(b"<Module>\0")
T = MODULE_POS - 29
print(f"strings base = {T:#x}")

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

# scan for tokens with prefix 0x02 (TypeDef): 0x02xxxxxx
# Also requires first record's token to start at 0x02000001.
import re
hits = []
# every 4 bytes scan for 0x02000001
pat = struct.pack("<I", 0x02000001)
s = 0
while True:
    p = data.find(pat, s)
    if p == -1: break
    hits.append(p)
    s = p + 1

print(f"0x02000001 hits: {len(hits)}")
for h in hits[:20]:
    print(f"  {h:#x}")

# For each hit, try to deduce stride by looking where 0x02000002 sits
pat2 = struct.pack("<I", 0x02000002)
hits2 = []
s = 0
while True:
    p = data.find(pat2, s)
    if p == -1: break
    hits2.append(p)
    s = p + 1
print(f"0x02000002 hits: {len(hits2)}")
for h in hits2[:20]:
    print(f"  {h:#x}")

# if pair found, stride = delta
if hits and hits2:
    strides = {}
    for a in hits:
        for b in hits2:
            d = b - a
            if 0 < d < 200:
                strides[d] = strides.get(d, 0) + 1
    print("stride candidates:", sorted(strides.items(), key=lambda x: -x[1])[:10])
