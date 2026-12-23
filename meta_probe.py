#!/usr/bin/env python3
import struct, sys

path = sys.argv[1] if len(sys.argv) > 1 else "global-metadata.dat"
data = open(path, "rb").read()
print(f"file size: {len(data)} bytes ({len(data)/1024/1024:.1f} MB)")

# sanity + version
sanity, version = struct.unpack_from("<II", data, 0)
print(f"sanity={sanity:#x} version={version}")

# первые 48 uint32 заголовка
vals = struct.unpack_from("<48I", data, 8)
print("\nidx  off   value      hex        plausible(size?)")
for i, v in enumerate(vals):
    # пары идут как (offset, size) начиная с idx 0
    tag = ""
    if v > 100000:
        tag = "BIG"
    print(f"{i:3d}  {8+i*4:4d}  {v:10d}  {v:#010x}  {tag}")

# ищем крупные пары (offset, size), где offset+size <= filesize
print("\nplausible (offset,size) pairs with size > 100000:")
for i in range(0, len(vals)-1, 2):
    off, sz = vals[i], vals[i+1]
    if sz > 100000 and off + sz <= len(data) and off > 0:
        print(f"  pair idx {i//2:2d}: off={off:#x} size={sz} ({sz/1024/1024:.1f} MB) end={off+sz:#x}")
