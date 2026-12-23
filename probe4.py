#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

S_OFF, S_SIZE = 0x138158, 319574
strings = data[S_OFF:S_OFF + S_SIZE]

def read_str(idx):
    if idx < 0 or idx >= len(strings):
        return None
    end = strings.find(b"\0", idx)
    if end == -1 or end - idx > 200:
        return None
    try:
        return strings[idx:end].decode("ascii")
    except Exception:
        return None

TD_OFF, TD_STRIDE = 0x611720, 32
F_OFF, F_STRIDE = 0xca7ea0, 12
M_OFF, M_STRIDE = 0x3eab9c, 20

# первая проверка: имена типов
print("first 15 type names from string table:")
for k in range(15):
    base = TD_OFF + k * TD_STRIDE
    nidx, nidx2 = struct.unpack_from("<ii", data, base)
    print(f"  td{k}: name_idx={nidx} -> {read_str(nidx)!r} | +4={nidx2} -> {read_str(nidx2)!r}")

# попробуем прочитать TypeDefinition как v39:
# name(4), namespace(4), byval(4), declaring(4), parent(4), element(4),
# genericContainer(4), flags(4) ... но проверим по факту
# Скорее всего name_idx по смещению 0, ns_idx по смещению 4.
tds = []
for k in range(6213):
    base = TD_OFF + k * TD_STRIDE
    nidx, nsidx = struct.unpack_from("<ii", data, base)
    name = read_str(nidx) or f"<bad:{nidx}>"
    ns = read_str(nsidx) if nsidx > 0 else ""
    # fieldStart / methodStart попробуем найти по паттерну
    tds.append({"name": name, "ns": ns, "raw": data[base:base + TD_STRIDE]})

# найти fieldStart/methodStart: в хвосте записи должны быть разумные индексы
def find_uint16_pair(raw):
    vals = struct.unpack("<16H", raw)
    return vals

# покажем сырые поля одного типа и предположения
print("\ntd0 words:", [hex(x) for x in struct.unpack("<8I", tds[0]["raw"])])
print("td0 u16 :", find_uint16_pair(tds[0]["raw"]))
