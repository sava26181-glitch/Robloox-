#!/usr/bin/env python3
import struct

data = open("global-metadata.dat", "rb").read()

print("=== bytes 0xfe3c1..0xfe3f0 ===")
print(data[0xfe3c1:0xfe3f0].hex())
print("at 0xfe3c4:", data[0xfe3c4:0xfe3f0].hex())

# (name, offset, stride, count) из заголовка
tables = [
    ("T01", 380, 4, 30295),
    ("T04", 4097348, 24, 409),
    ("T05", 4107164, 20, 41639),
    ("T06", 4939944, 32, 198841),
    ("T07", 11302856, 12, 3610),
    ("T08", 11346176, 12, 22499),
    ("T10", 13198964, 12, 5977),
    ("T11", 13270688, 12, 182910),
    ("T12", 15465608, 12, 112698),
    ("T13", 16817984, 14, 5786),
    ("T14", 16898988, 4, 1947),
    ("T15", 16906776, 16, 4089),
    ("T16", 16972200, 4, 9917),
]

TOK = {
    0x01: "TypeRef", 0x02: "TypeDef", 0x04: "Field", 0x06: "MethodDef",
    0x08: "Param", 0x0A: "MemberRef", 0x11: "StandAloneSig", 0x14: "Event",
    0x17: "Property", 0x1B: "TypeSpec", 0x20: "Assembly", 0x23: "AssemblyRef",
    0x2A: "GenericParam", 0x2B: "MethodSpec", 0x2C: "GenericParamConstraint",
}

for name, off, stride, count in tables:
    print(f"\n{name}  off={off:#x}  stride={stride}  count={count}")
    hits = []
    for uoff in range(0, stride - 3, 4):
        toks = [struct.unpack_from("<I", data, off + k*stride + uoff)[0]
                for k in range(5)]
        hi = [t >> 24 for t in toks]
        if all(0x01 <= h <= 0x2c for h in hi) and len(set(hi)) == 1:
            tname = TOK.get(hi[0], f"0x{hi[0]:02x}")
            hits.append((uoff, tname, toks[0]))
    if hits:
        for uoff, tname, t in hits:
            print(f"  token@{uoff:2d} -> {tname}  (e.g. {t:#x})")
    else:
        print("  no token pattern")
