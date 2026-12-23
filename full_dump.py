#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

# --- strings base: <Module> at 0xfe3de, index 26 ---
T = 0xfe3de - 26
print("T =", hex(T), "check:", data[T+26:T+26+9])

def rs(idx):
    pos = T + idx
    if idx <= 0 or pos >= N: return None
    e = data.find(b"\0", pos)
    if e == -1 or e - pos > 200: return None
    try: return data[pos:e].decode("ascii")
    except: return None

print("rs(26) =", repr(rs(26)))

# --- find TypeDef table: record 0 nameIndex=26, namespaceIndex=0 ---
pat = struct.pack("<ii", 26, 0)
hits = []
s = 0
while True:
    p = data.find(pat, s)
    if p == -1: break
    hits.append(p); s = p + 1
print("candidate starts:", len(hits))

TD_OFF = TD_STRIDE = None
TD_TOKEN_OFF = None
for h in hits:
    for stride in (88, 84, 92, 80):
        for tok_off in (84, 80):
            if h + stride*5 + tok_off + 4 > N: continue
            ok = True
            for k in range(5):
                v = struct.unpack_from("<I", data, h + k*stride + tok_off)[0]
                if v != 0x02000001 + k:
                    ok = False; break
            if ok:
                # verify names valid for first 20 records
                good = 0
                for k in range(20):
                    ni = struct.unpack_from("<i", data, h + k*stride)[0]
                    ns = struct.unpack_from("<i", data, h + k*stride + 4)[0]
                    if rs(ni) and (ns == 0 or rs(ns)): good += 1
                if good >= 15:
                    TD_OFF, TD_STRIDE, TD_TOKEN_OFF = h, stride, tok_off
                    print(f"FOUND TypeDef: off={h:#x} stride={stride} token@{tok_off}")
                    break
            if TD_OFF: break
        if TD_OFF: break
    if TD_OFF: break

if not TD_OFF:
    raise SystemExit("TypeDef not found")

# count records
cnt = 0
while TD_OFF + (cnt+1)*TD_STRIDE <= N:
    tok = struct.unpack_from("<I", data, TD_OFF + cnt*TD_STRIDE + TD_TOKEN_OFF)[0]
    if (tok >> 24) != 0x02:
        break
    cnt += 1
print("TypeDef count:", cnt)

F_OFF, F_STRIDE, F_COUNT = 0xebfc88, 12, 112698
M_OFF, M_STRIDE, M_COUNT = 0x4b60a8, 32, 198841

out = open("dump.cs", "w", encoding="utf-8")
for i in range(cnt):
    b = TD_OFF + i*TD_STRIDE
    ni, ns = struct.unpack_from("<ii", data, b)
    name = rs(ni) or f"<bad:{ni}>"
    nspace = rs(ns) if ns else ""
    full = f"{nspace}.{name}" if nspace else name
    fieldStart, methodStart = struct.unpack_from("<ii", data, b + 32)
    mcnt, pcnt, fcnt, ecnt = struct.unpack_from("<HHHH", data, b + 64)
    out.write(f"\nclass {full} // token={struct.unpack_from('<I', data, b+TD_TOKEN_OFF)[0]:#x}\n")
    for k in range(fcnt):
        fi = fieldStart + k
        if fi >= F_COUNT: break
        fb = F_OFF + fi*F_STRIDE
        fni = struct.unpack_from("<i", data, fb)[0]
        fn = rs(fni) or f"<bad>"
        out.write(f"  field {fn}\n")
    for k in range(mcnt):
        mi = methodStart + k
        if mi >= M_COUNT: break
        mb = M_OFF + mi*M_STRIDE
        mni = struct.unpack_from("<i", data, mb)[0]
        mn = rs(mni) or f"<bad>"
        out.write(f"  method {mn}\n")
out.close()
print("wrote dump.cs")
