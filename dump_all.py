#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)
print(f"file={N}")

# ---- 1. strings base ----
known = [b"Player\0", b"System\0", b"GameObject\0", b"Transform\0", b"UnityEngine\0"]
pos = [data.find(k) for k in known]
pos = [p for p in pos if p != -1]
if not pos:
    raise SystemExit("no known strings")
lo = min(pos)
def is_txt(b): return 32 <= b < 127 or b in (0, 9, 10, 13)
start = lo
while start > 0 and is_txt(data[start-1]):
    start -= 1
# extend forward while mostly text
end = max(pos)
while end < N and is_txt(data[end]):
    end += 1
S_OFF, S_END = start, end
strings = data[S_OFF:S_END]
print(f"strings: {S_OFF:#x}..{S_END:#x} size={S_END-S_OFF}")

def read_str(idx):
    if idx < 0 or idx >= len(strings):
        return None
    e = strings.find(b"\0", idx)
    if e == -1 or e - idx > 200:
        return None
    try:
        return strings[idx:e].decode("ascii")
    except Exception:
        return None

ident = re.compile(r"^[A-Za-z_<][A-Za-z0-9_<>`.]*$")
def valid_idx(idx):
    s = read_str(idx)
    return s is not None and bool(ident.match(s))

# ---- 2. find TypeDef by "<Module>" or "Object" ----
anchor = None
for word in (b"<Module>\0", b"Object\0"):
    a = data.find(word)
    if a != -1:
        idx = a - S_OFF
        anchor = (word, idx)
        print(f"anchor {word!r} at {a:#x} idx={idx}")
        break
if anchor is None:
    raise SystemExit("no anchor string")

idx = anchor[1]
packed = struct.pack("<i", idx)
hits = []
s = 0
while True:
    p = data.find(packed, s)
    if p == -1: break
    hits.append(p)
    s = p + 1
print(f"anchor hits: {len(hits)}")
for h in hits[:10]:
    print(f"  {h:#x}")

# try each hit + stride
best = None
for h in hits:
    for stride in range(20, 121, 4):
        ok = 0
        for k in range(15):
            base = h + k * stride
            if base + 8 > N: break
            n_i, ns_i = struct.unpack_from("<ii", data, base)
            if valid_idx(n_i) and (ns_i == 0 or valid_idx(ns_i)):
                ok += 1
        if ok >= 14:
            if best is None or ok > best[0]:
                best = (ok, h, stride)
print("best TypeDef:", best)

if best is None:
    raise SystemExit("TypeDef not found")

_, TD_OFF, TD_STRIDE = best

# count TypeDefs by walking until invalid
tds = []
base = TD_OFF
while base + TD_STRIDE <= N:
    n_i, ns_i = struct.unpack_from("<ii", data, base)
    if not valid_idx(n_i):
        break
    tds.append((base, n_i, ns_i))
    base += TD_STRIDE
print(f"typeDefs: {len(tds)}")

# ---- 3. fields and methods tables (known from probe3) ----
F_OFF, F_STRIDE, F_COUNT = 0xca7ea0, 12, 182910
M_OFF, M_STRIDE, M_COUNT = 0x3eab9c, 20, 41639

# verify field name offset (0 or 4?)
def guess_name_offset(off, stride, count):
    for no in (0, 4, 8):
        ok = 0
        for k in range(min(count, 50)):
            v = struct.unpack_from("<i", data, off + k*stride + no)[0]
            if valid_idx(v): ok += 1
        print(f"  table {off:#x} stride {stride} name_off {no}: {ok}/50")
        if ok > 45:
            return no
    return 0

print("fields name offset:")
F_NAME_OFF = guess_name_offset(F_OFF, F_STRIDE, F_COUNT)
print("methods name offset:")
M_NAME_OFF = guess_name_offset(M_OFF, M_STRIDE, M_COUNT)

# ---- 4. find fieldStart/methodStart offsets inside TypeDef ----
# look for two int32 positions where values are monotonic and within ranges
def find_starts():
    # sample first 100 tds
    samples = [data[off:off+TD_STRIDE] for off,_,_ in tds[:100]]
    for p1 in range(0, TD_STRIDE-4, 4):
        vals1 = [struct.unpack_from("<i", s, p1)[0] for s in samples]
        if not all(0 <= v < F_COUNT for v in vals1): continue
        # must be non-decreasing (allow equal? fieldStart increases by field_count)
        if any(vals1[i] > vals1[i+1] for i in range(len(vals1)-1)): continue
        for p2 in range(p1+4, TD_STRIDE-4, 4):
            vals2 = [struct.unpack_from("<i", s, p2)[0] for s in samples]
            if not all(0 <= v < M_COUNT for v in vals2): continue
            if any(vals2[i] > vals2[i+1] for i in range(len(vals2)-1)): continue
            return p1, p2
    return None, None

FS_OFF, MS_OFF = find_starts()
print("fieldStart off:", FS_OFF, "methodStart off:", MS_OFF)

# ---- 5. dump ----
out = open("dump_classes.txt", "w", encoding="utf-8")
for i, (base, n_i, ns_i) in enumerate(tds):
    name = read_str(n_i) or f"<bad:{n_i}>"
    ns = read_str(ns_i) if ns_i else ""
    full = f"{ns}.{name}" if ns else name
    out.write(f"class {full}\n")
    if FS_OFF is not None:
        f_start = struct.unpack_from("<i", data, base + FS_OFF)[0]
        m_start = struct.unpack_from("<i", data, base + MS_OFF)[0]
        if i + 1 < len(tds):
            nf_start = struct.unpack_from("<i", data, tds[i+1][0] + FS_OFF)[0]
            nm_start = struct.unpack_from("<i", data, tds[i+1][0] + MS_OFF)[0]
            f_cnt = nf_start - f_start
            m_cnt = nm_start - m_start
        else:
            f_cnt = F_COUNT - f_start
            m_cnt = M_COUNT - m_start
        out.write(f"  fields {f_start}..{f_start+f_cnt}\n")
        for k in range(f_start, min(f_start+f_cnt, F_COUNT)):
            fi = struct.unpack_from("<i", data, F_OFF + k*F_STRIDE + F_NAME_OFF)[0]
            fn = read_str(fi) or f"<bad:{fi}>"
            out.write(f"    {fn}\n")
        out.write(f"  methods {m_start}..{m_start+m_cnt}\n")
        for k in range(m_start, min(m_start+m_cnt, M_COUNT)):
            mi = struct.unpack_from("<i", data, M_OFF + k*M_STRIDE + M_NAME_OFF)[0]
            mn = read_str(mi) or f"<bad:{mi}>"
            out.write(f"    {mn}\n")
out.close()
print("wrote dump_classes.txt")
