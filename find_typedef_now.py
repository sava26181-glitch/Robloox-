#!/usr/bin/env python3
import struct

data = open("global-metadata.dat", "rb").read()
N = len(data)
T = 0xfe3c4

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

H = 0xb8dfd4
STRIDE = 172

# print first 8 records as int32 words
for i in range(8):
    b = H + i*STRIDE
    words = struct.unpack_from("<43i", data, b)  # 172/4 = 43
    print(f"\n=== rec {i} @ {b:#x} ===")
    for j in range(0, 43, 4):
        vals = words[j:j+4]
        print(f"  +{j*4:3d}: {vals}")
    ni, ns = words[0], words[1]
    print(f"  name={rs(ni)!r}  ns={rs(ns)!r}")

# search for tokens 0x02000001..0x02000010 inside first 50 records
print("\n--- token scan ---")
for i in range(50):
    b = H + i*STRIDE
    for off in range(0, STRIDE-3, 4):
        v = struct.unpack_from("<I", data, b+off)[0]
        if (v >> 24) == 0x02 and (v & 0xFFFFFF) == i+1:
            print(f"  rec {i} token@{off}: {v:#x}")
            break
