#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

MODULE_POS = data.find(b"<Module>\0")
T = MODULE_POS - 29

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

# FieldDef: 0xebfc88, stride 12, name at +0
F_OFF, F_STRIDE, F_COUNT = 0xebfc88, 12, 112698
# MethodDef: 0x4b60a8, stride 32, name at +0
M_OFF, M_STRIDE, M_COUNT = 0x4b60a8, 32, 198841

fields = []
for k in range(F_COUNT):
    b = F_OFF + k * F_STRIDE
    ni = struct.unpack_from("<i", data, b)[0]
    nm = rs(ni)
    if nm: fields.append(nm)

methods = []
for k in range(M_COUNT):
    b = M_OFF + k * M_STRIDE
    ni = struct.unpack_from("<i", data, b)[0]
    nm = rs(ni)
    if nm: methods.append(nm)

print(f"fields: {len(fields)}, methods: {len(methods)}")

open("fields.txt", "w").write("\n".join(fields))
open("methods.txt", "w").write("\n".join(methods))
print("wrote fields.txt, methods.txt")

# quick search
for kw in ("health", "team", "position", "camera", "matrix", "bone", "aim", "weapon"):
    hits = [m for m in methods if kw in m.lower()][:20]
    print(f"\n[{kw}] methods: {hits}")
    fhits = [f for f in fields if kw in f.lower()][:20]
    print(f"[{kw}] fields: {fhits}")
