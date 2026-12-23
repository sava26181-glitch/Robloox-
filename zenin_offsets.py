#!/usr/bin/env python3
import struct

data = open("libZeninRuntime.dylib", "rb").read()
N = len(data)

words = [b"health", b"team", b"position", b"viewMatrix", b"bone",
         b"Camera", b"Player", b"enemy", b"target", b"aim", b"weapon"]

print("=== строки в dylib ===")
for w in words:
    p = data.find(w)
    print(f"{w.decode():12s}: {hex(p) if p != -1 else 'нет'}")

def is_off(v): return 0x8 <= v <= 0x800 and v % 4 == 0

blocks = []
i = 0
while i < N - 32:
    if is_off(struct.unpack_from("<I", data, i)[0]):
        j = i; cnt = 0
        while j < N - 4 and is_off(struct.unpack_from("<I", data, j)[0]):
            cnt += 1; j += 4
        if cnt >= 5:
            blocks.append((i, cnt)); i = j; continue
    i += 4

print(f"\n=== блоки смещений: {len(blocks)} ===")
for off, cnt in blocks[:30]:
    vals = [struct.unpack_from("<I", data, off + k*4)[0] for k in range(min(cnt, 10))]
    print(f"  {off:#x} n={cnt}: {[hex(v) for v in vals]}")
