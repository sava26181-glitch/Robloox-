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

# find all 0x02000001
pat = struct.pack("<I", 0x02000001)
hits = []
s = 0
while True:
    p = data.find(pat, s)
    if p == -1: break
    hits.append(p); s = p + 1

TD_STRIDE = 88
best = None
for h in hits:
    # token at +84 of record -> record starts at h - 84
    base = h - 84
    if base < 0: continue
    # chain check: next tokens at base + k*88 + 84
    ok = 1
    for k in range(1, 20):
        p2 = base + k * TD_STRIDE + 84
        if p2 + 4 > N: break
        v = struct.unpack_from("<I", data, p2)[0]
        if v == 0x02000001 + k: ok += 1
        else: break
    if ok >= 15:
        if best is None or ok > best[0]:
            best = (ok, base)
print("best chain:", best)

if best:
    ok, TD_OFF = best
    n = (N - TD_OFF) // TD_STRIDE
    # walk until invalid
    tds = []
    for k in range(200000):
        b = TD_OFF + k * TD_STRIDE
        if b + TD_STRIDE > N: break
        token = struct.unpack_from("<I", data, b + 84)[0]
        if (token >> 24) != 0x02: break
        tds.append(b)
    print(f"TypeDef count = {len(tds)}")
    for k in range(5):
        b = tds[k]
        ni, ns = struct.unpack_from("<ii", data, b)
        print(f"  {k}: name={rs(ni)!r} ns={rs(ns)!r}")

    # offsets in record (int32)
    # 0:name 4:namespace 8:byval 12:declaring 16:parent 20:element
    # 24:generic 28:flags 32:fieldStart 36:methodStart 40:eventStart 44:propStart
    # ... 64..80: 8x uint16 counts; 80:bitfield 84:token
    F_OFF, F_STRIDE = 0xebfc88, 12
    M_OFF, M_STRIDE = 0x4b60a8, 32

    out = open("dump_classes.txt", "w", encoding="utf-8")
    for i, b in enumerate(tds):
        ni, ns = struct.unpack_from("<ii", data, b)
        name = rs(ni) or f"<bad:{ni}>"
        nsstr = rs(ns) if ns else ""
        full = f"{nsstr}.{name}" if nsstr else name
        f_start, m_start = struct.unpack_from("<ii", data, b + 32)
        # count = next type's start - current, or use uint16 at +64..80
        f_cnt, m_cnt = struct.unpack_from("<HH", data, b + 64)  # guess: method_count, property_count
        # real: +64=method_count, +66=property_count, +68=field_count, +70=event_count
        m_cnt = struct.unpack_from("<H", data, b + 64)[0]
        f_cnt = struct.unpack_from("<H", data, b + 68)[0]
        out.write(f"\nclass {full}\n")
        for k in range(f_cnt):
            fb = F_OFF + (f_start + k) * F_STRIDE
            fni = struct.unpack_from("<i", data, fb)[0]
            fn = rs(fni) or f"<bad>"
            ftype = struct.unpack_from("<i", data, fb + 4)[0]
            out.write(f"  field {fn}  type={ftype}\n")
        for k in range(m_cnt):
            mb = M_OFF + (m_start + k) * M_STRIDE
            mni = struct.unpack_from("<i", data, mb)[0]
            mn = rs(mni) or f"<bad>"
            out.write(f"  method {mn}\n")
    out.close()
    print("wrote dump_classes.txt")
