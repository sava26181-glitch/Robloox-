#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

# 1. где лежат известные строки
for k in (b"System\0", b"UnityEngine\0", b"GameObject\0", b"Player\0", b"Transform\0"):
    p = data.find(k)
    print(f"{k!r}: {hex(p) if p != -1 else None}")

# 2. первый найденный System — кандидат на начало/середину таблицы строк.
# Строковая таблица IL2CPP начинается с пустой строки (0x00), затем строки.
# Ищем назад до последовательности нулей/начала таблицы: просто возьмём
# кандидат = позиция первого "System\0" минус 0? Таблица строк содержит
# все имена подряд; индексы в TypeDef — смещения от начала таблицы.
# Попробуем: string_table_start = позиция "System\0" - offset, где offset
# неизвестен. Зато можно проверить: если name_idx в TypeDef указывает
# на "Player"/"Camera"/"Transform", то name_idx + table_start = позиция строки.
p_sys = data.find(b"System\0")
p_player = data.find(b"Player\0")
p_cam = data.find(b"Camera\0")
print("p_sys", hex(p_sys), "p_player", hex(p_player), "p_cam", hex(p_cam))

# 3. TypeDef таблица: ищем stride 32 (как раньше) по валидным индексам,
# но теперь валидность проверяем по попаданию в регион строк.
# Регион строк: от p_sys-10000 до p_player+200000 примерно.
S_LO = max(0, p_sys - 50000)
S_HI = min(N, p_player + 300000)
print(f"strings region guess: {S_LO:#x}..{S_HI:#x}")

def is_ascii(b):
    return 32 <= b < 127 or b in (0,)

# уточним начало таблицы: идём назад от p_sys, пока байты ascii/0
s = p_sys
while s > 0 and is_ascii(data[s - 1]):
    s -= 1
e = p_player
while e < N and is_ascii(data[e]):
    e += 1
print(f"strings exact: {s:#x}..{e:#x} size={e-s}")

S_OFF = s
strings = data[S_OFF:e]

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

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid(idx):
    s2 = read_str(idx)
    return s2 is not None and bool(ident.match(s2))

# 4. ищем TypeDef: stride 32, первые два int32 — name/ns
# но теперь валидность: read_str(name_idx) осмысленно.
best = None
for stride in (32, 28, 36, 24, 40):
    for off in range(0, N - stride * 100, 4):
        # быстрый префильтр
        ok = 0
        for k in range(8):
            base = off + k * stride
            n_i, ns_i = struct.unpack_from("<ii", data, base)
            if valid(n_i) and (ns_i == 0 or valid(ns_i)):
                ok += 1
        if ok < 7:
            continue
        ok2 = 0
        for k in range(200):
            base = off + k * stride
            if base + 8 > N:
                break
            n_i, ns_i = struct.unpack_from("<ii", data, base)
            if valid(n_i) and (ns_i == 0 or valid(ns_i)):
                ok2 += 1
        r = ok2 / 200
        if r > 0.85:
            if best is None or r > best[0]:
                best = (r, off, stride)
                print(f"cand off={off:#x} stride={stride} ratio={r:.3f}")

print("best:", best)
