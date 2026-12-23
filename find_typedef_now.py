#!/usr/bin/env python3
import struct

data = open("global-metadata.dat", "rb").read()
N = len(data)

T = 0xfe3c4
assert data[T+26:T+35] == b"<Module>\x00", "T wrong"
print("strings T OK, <Module> idx 26")

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

F_COUNT = 112698
M_COUNT = 198841

# record 0: nameIndex=26, namespaceIndex=0
pat = struct.pack("<ii", 26, 0)
hits = []
s = 0
while True:
    p = data.find(pat, s)
    if p == -1: break
    hits.append(p); s = p + 1
print("candidates:", len(hits))

best = None
for h in hits:
    for stride in range(64, 200, 4):
        # проверяем 40 записей: имена валидны
        ok = 0
        for k in range(40):
            b = h + k*stride
            if b + 8 > N: break
            ni, ns = struct.unpack_from("<ii", data, b)
            if rs(ni) and (ns == 0 or rs(ns)):
                ok += 1
        if ok < 35: continue
        # ищем fieldStart/methodStart: два int32 в записи, где значения монотонно растут
        # в пределах [0, F_COUNT] / [0, M_COUNT]
        for f_off in range(8, stride-8, 4):
            fv = [struct.unpack_from("<i", data, h + k*stride + f_off)[0] for k in range(20)]
            if not all(0 <= v < F_COUNT for v in fv): continue
            if any(fv[i] > fv[i+1] for i in range(19)): continue
            for m_off in range(f_off+4, stride-8, 4):
                mv = [struct.unpack_from("<i", data, h + k*stride + m_off)[0] for k in range(20)]
                if not all(0 <= v < M_COUNT for v in mv): continue
                if any(mv[i] > mv[i+1] for i in range(19)): continue
                score = ok
                if best is None or score > best[0]:
                    best = (score, h, stride, f_off, m_off)
                    print(f"HIT score={ok} off={h:#x} stride={stride} f@{f_off} m@{m_off}")
        # если f/m не нашли — всё равно интересно
        if best is None:
            best = (ok, h, stride, None, None)
            print(f"cand off={h:#x} stride={stride} ok={ok} (no f/m)")

print("BEST:", best)

if best and best[3] is not None:
    _, h, stride, f_off, m_off = best
    # count TypeDefs
    cnt = 0
    while h + (cnt+1)*stride <= N:
        ni, ns = struct.unpack_from("<ii", data, h + cnt*stride)
        if not rs(ni): break
        cnt += 1
    print("TypeDef count:", cnt)

    F_OFF, F_STRIDE = 0xebfc88, 12
    M_OFF, M_STRIDE = 0x4b60a8, 32

    out = open("dump.cs", "w", encoding="utf-8")
    for i in range(cnt):
        b = h + i*stride
        ni, ns = struct.unpack_from("<ii", data, b)
        name = rs(ni) or f"<bad:{ni}>"
        nspace = rs(ns) if ns else ""
        full = f"{nspace}.{name}" if nspace else name
        fstart = struct.unpack_from("<i", data, b + f_off)[0]
        mstart = struct.unpack_from("<i", data, b + m_off)[0]
        # попробуем считать count через uint16 после 64
        out.write(f"\nclass {full}\n")
        # для полей: от fstart до следующего fstart (или ограничим)
        for k in range(0, 200):  # до 200 полей на класс
            fi = fstart + k
            if fi >= F_COUNT: break
            fni = struct.unpack_from("<i", data, F_OFF + fi*F_STRIDE)[0]
            fn = rs(fni)
            if not fn: break
            out.write(f"  field {fn}\n")
        for k in range(0, 200):
            mi = mstart + k
            if mi >= M_COUNT: break
            mni = struct.unpack_from("<i", data, M_OFF + mi*M_STRIDE)[0]
            mn = rs(mni)
            if not mn: break
            out.write(f"  method {mn}\n")
    out.close()
    print("wrote dump.cs")
else:
    print("no field/method offsets found; check candidates manually")
