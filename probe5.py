#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

# 1. ищем известные строки в файле
known = [b"System\0", b"UnityEngine\0", b"Object\0", b"GameObject\0", b"Player\0"]
hits = {}
for k in known:
    start = 0
    pos = []
    while True:
        p = data.find(k, start)
        if p == -1:
            break
        pos.append(p)
        start = p + 1
    hits[k] = pos
    print(k, "->", [hex(x) for x in pos[:5]], "count", len(pos))

# 2. определяем регион строк: минимальный-максимальный из hits
allpos = [p for v in hits.values() for p in v]
if not allpos:
    raise SystemExit("no known strings")
lo, hi = min(allpos), max(allpos)
print(f"strings region approx: {lo:#x} .. {hi:#x}")

# расширим регион: идём назад/вперёд до большого блока нулей/бинарных данных
def is_text(b):
    return 32 <= b < 127 or b in (9, 10, 13, 0)

# назад
start = lo
while start > 0 and is_text(data[start - 1]):
    start -= 1
# вперёд
end = hi
while end < N and is_text(data[end]):
    end += 1
print(f"strings region exact: {start:#x} .. {end:#x} size={end-start}")

S_OFF, S_END = start, end
strings = data[S_OFF:S_END]

def read_str(idx):
    if idx < 0 or idx >= len(strings):
        return None
    # idx внутри strings — относительный
    end2 = strings.find(b"\0", idx)
    if end2 == -1 or end2 - idx > 200:
        return None
    try:
        return strings[idx:end2].decode("ascii")
    except Exception:
        return None

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid(idx):
    s = read_str(idx)
    return s is not None and bool(ident.match(s))

# 3. сканируем файл на таблицу TypeDef: stride 20..48, первые два int32 — name/ns
cands = []
for stride in range(20, 49, 4):
    for off in range(0, N - stride * 100, 4):
        # быстрый префильтр: первые 10 записей валидны
        ok = 0
        for k in range(10):
            base = off + k * stride
            n_i, ns_i = struct.unpack_from("<ii", data, base)
            if valid(n_i) and (ns_i == 0 or valid(ns_i)):
                ok += 1
        if ok < 9:
            continue
        # посчитать по 500 записям
        ok = 0
        for k in range(500):
            base = off + k * stride
            if base + 8 > N:
                break
            n_i, ns_i = struct.unpack_from("<ii", data, base)
            if valid(n_i) and (ns_i == 0 or valid(ns_i)):
                ok += 1
        ratio = ok / 500
        if ratio > 0.8:
            cands.append((ratio, off, stride))
            print(f"cand off={off:#x} stride={stride} ratio={ratio:.3f}")

print("total cands:", len(cands))
