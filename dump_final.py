#!/usr/bin/env python3
import struct, re

data = open("global-metadata.dat", "rb").read()
N = len(data)

S_OFF, S_END = 0xfe3c1, 0x1e2494
strings = data[S_OFF:S_END]

def rs(idx):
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
def valid(i):
    s = rs(i)
    return s is not None and bool(ident.match(s))

TD_OFF, TD_STRIDE = 0x611720, 32
TD_COUNT = 198841 // 32  # 6213

print("first 5 records:")
for k in range(5):
    base = TD_OFF + k * TD_STRIDE
    words = struct.unpack("<8i", data[base:base + 32])
    print(f"  {k}: {words}")

# try to locate fieldStart/methodStart
# TypeDef v39 layout (Il2CppTypeDefinition):
#   nameIndex(4) namespaceIndex(4) byvalTypeIndex(4) declaringTypeIndex(4)
#   parentIndex(4) elementTypeIndex(4) genericContainerIndex(4) flags(4)
#   fieldStart(4) methodStart(4) eventStart(4) propertyStart(4)
#   nestedTypesStart(4) interfacesStart(4) vtableStart(4) interfaceOffsetsStart(4)
#   method_count(2) property_count(2) field_count(2) event_count(2)
#   nested_type_count(2) vtable_count(2) interfaces_count(2) interface_offsets_count(2)
#   bitfield(4) token(4)
# => total = 16*4 + 8*2 + 4 + 4 = 64 + 16 + 8 = 88? no, 88 > 32.
# Hmm 32 bytes is too small for full v39 TypeDef. Maybe TD_STRIDE=32 is actually
# something else (e.g. FieldDefinition is 12, MethodDefinition is 20 ...).
# Let's just read first two int32 as name/namespace and see.

ok = 0
for k in range(TD_COUNT):
    base = TD_OFF + k * TD_STRIDE
    n_i, ns_i = struct.unpack_from("<ii", data, base)
    if valid(n_i) and (ns_i == 0 or valid(ns_i)):
        ok += 1
print(f"valid name/ns pairs: {ok}/{TD_COUNT}")

# print first 20 names to confirm
for k in range(20):
    base = TD_OFF + k * TD_STRIDE
    n_i, ns_i = struct.unpack_from("<ii", data, base)
    print(f"  {k}: name={rs(n_i)!r} ns={rs(ns_i)!r}")

# if names still garbage, try 0x611720 as MethodDefinition table?
# try reading with stride from field/method counts
