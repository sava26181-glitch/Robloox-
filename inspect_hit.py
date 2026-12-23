#!/usr/bin/env python3
import struct

data = open("global-metadata.dat", "rb").read()
N = len(data)

# hex around first hits
for h in (0x4cd789, 0x4cd909, 0x4cd929, 0x4e3389):
    print(f"\n=== {h:#x} ===")
    for row in range(0, 64, 16):
        chunk = data[h+row:h+row+16]
        hexs = " ".join(f"{b:02x}" for b in chunk)
        asc  = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"{h+row:#010x}  {hexs:<48}  {asc}")

# also look for stride 164 at plausible offsets: maybe TypeDef base is aligned to 4
# look for repeated 0x02000001 with step 164 from any hit
print("\n=== check 0x4cd789 + k*164 ===")
base = 0x4cd789
for k in range(6):
    p = base + k * 164
    v = struct.unpack_from("<I", data, p)[0]
    print(f"  k={k} p={p:#x} v={v:#010x}")
