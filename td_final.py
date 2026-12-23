#!/usr/bin/env python3
import struct

data = open("global-metadata.dat", "rb").read()
N = len(data)

T = 0xfe3c4
print("check <Module> at T+29:", data[T+29:T+29+9])

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

print("sample idx 29 ->", repr(rs(29)))

F_OFF, F_STRIDE, F_COUNT = 0xebfc88, 12, 112698
M_OFF, M_STRIDE, M_COUNT = 0x4b60a8, 32, 198841

fields = []
for k in range(F_COUNT):
    ni = struct.unpack_from("<i", data, F_OFF + k * F_STRIDE)[0]
    nm = rs(ni)
    if nm: fields.append(nm)

methods = []
for k in range(M_COUNT):
    ni = struct.unpack_from("<i", data, M_OFF + k * M_STRIDE)[0]
    nm = rs(ni)
    if nm: methods.append(nm)

open("fields.txt", "w").write("\n".join(fields))
open("methods.txt", "w").write("\n".join(methods))
print(f"fields {len(fields)}, methods {len(methods)}")

for kw in ("health", "team", "position", "camera", "matrix", "bone", "aim", "weapon", "player", "enemy", "target"):
    fh = [f for f in fields if kw in f.lower()][:15]
    mh = [m for m in methods if kw in m.lower()][:15]
    print(f"\n[{kw}] F:{fh}")
    print(f"[{kw}] M:{mh}")
