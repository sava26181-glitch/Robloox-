#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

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

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid(i):
    s = rs(i); return s is not None and bool(ident.match(s))

# TypeDef stride = 164
# token is at some offset within record. find by alignment: token 0x02000001 at X, 0x02000002 at X+164 ...
pat1 = struct.pack("<I", 0x02000001)
hits1 = []
s = 0
while True:
    p = data.find(pat1, s)
    if p == -1: break
    hits1.append(p); s = p + 1

STRIDE = 164
best = None
for h in hits1:
    # check sequence
    ok = 0
    for k in range(1, 50):
        expected = 0x02000001 + k
        v = struct.unpack_from("<I", data, h + k * STRIDE)[0]
        if v == expected: ok += 1
        else: break
    if ok >= 30:
        if best is None or ok > best[0]:
            best = (ok, h)
print("best chain:", best)

if best:
    ok, TOK_OFF = best
    # find nameIndex: look for int32 in record pointing to "<Module>" (idx 29)
    base0 = TOK_OFF - STRIDE  # token of record 0 = 0x02000001 at TOK_OFF
    for field_off in range(0, STRIDE - 4, 4):
        v = struct.unpack_from("<i", data, base0 + field_off)[0]
        if v == 29:
            print(f"nameIndex @ +{field_off}")
    # also check for 0 name (empty <Module> namespace)
    for field_off in range(0, STRIDE - 4, 4):
        v = struct.unpack_from("<i", data, base0 + field_off)[0]
        if v == 0:
            print(f"zero (namespace?) @ +{field_off}")
