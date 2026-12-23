#!/usr/bin/env python3
"""
il2cpp_meta.py — parse global-metadata.dat v39 (Unity 6) + Mach-O UnityFramework.
Usage:
  python3 il2cpp_meta.py global-metadata.dat UnityFramework
Outputs:
  dump_classes.txt  — classes, fields (with offsets), methods
"""
import struct, sys, json

class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0
    def u8(self):  v = self.d[self.p]; self.p += 1; return v
    def u16(self): v = struct.unpack_from('<H', self.d, self.p)[0]; self.p += 2; return v
    def u32(self): v = struct.unpack_from('<I', self.d, self.p)[0]; self.p += 4; return v
    def i32(self): v = struct.unpack_from('<i', self.d, self.p)[0]; self.p += 4; return v
    def u64(self): v = struct.unpack_from('<Q', self.d, self.p)[0]; self.p += 8; return v
    def i64(self): v = struct.unpack_from('<q', self.d, self.p)[0]; self.p += 8; return v
    def skip(self, n): self.p += n
    def seek(self, n): self.p = n
    def cstr(self):
        end = self.d.index(b'\0', self.p)
        s = self.d[self.p:end].decode('utf-8', 'replace')
        self.p = end + 1
        return s
    def cstr_at(self, off):
        end = self.d.index(b'\0', off)
        return self.d[off:end].decode('utf-8', 'replace')

class Il2CppMetadata:
    # v39 header layout (Unity 6000.x, IL2CPP 39)
    # source: Il2CppDumper Metadata.cs for v39
    def __init__(self, path):
        with open(path, 'rb') as f:
            self.data = f.read()
        r = Reader(self.data)
        self.sanity = r.u32()
        self.version = r.u32()
        if self.sanity != 0xFAB11BAF:
            raise SystemExit(f"bad magic {self.sanity:#x}")
        if self.version != 39:
            raise SystemExit(f"unsupported version {self.version}")
        # v39 header fields (order from Metadata.cs v39)
        self.string_literal_offset = r.u32(); self.string_literal_size = r.u32()
        self.string_literal_data_offset = r.u32(); self.string_literal_data_size = r.u32()
        self.string_offset = r.u32(); self.string_size = r.u32()
        self.events_offset = r.u32(); self.events_size = r.u32()
        self.properties_offset = r.u32(); self.properties_size = r.u32()
        self.methods_offset = r.u32(); self.methods_size = r.u32()
        self.parameter_default_values_offset = r.u32(); self.parameter_default_values_size = r.u32()
        self.field_default_values_offset = r.u32(); self.field_default_values_size = r.u32()
        self.field_and_parameter_default_value_data_offset = r.u32()
        self.field_and_parameter_default_value_data_size = r.u32()
        self.field_marshaled_sizes_offset = r.u32(); self.field_marshaled_sizes_size = r.u32()
        self.parameters_offset = r.u32(); self.parameters_size = r.u32()
        self.fields_offset = r.u32(); self.fields_size = r.u32()
        self.generic_parameters_offset = r.u32(); self.generic_parameters_size = r.u32()
        self.generic_parameter_constraints_offset = r.u32(); self.generic_parameter_constraints_size = r.u32()
        self.generic_containers_offset = r.u32(); self.generic_containers_size = r.u32()
        self.nested_types_offset = r.u32(); self.nested_types_size = r.u32()
        self.interfaces_offset = r.u32(); self.interfaces_size = r.u32()
        self.vtable_methods_offset = r.u32(); self.vtable_methods_size = r.u32()
        self.interface_offsets_offset = r.u32(); self.interface_offsets_size = r.u32()
        self.type_definitions_offset = r.u32(); self.type_definitions_size = r.u32()
        self.images_offset = r.u32(); self.images_size = r.u32()
        self.assemblies_offset = r.u32(); self.assemblies_size = r.u32()
        self.field_refs_offset = r.u32(); self.field_refs_size = r.u32()
        self.referenced_assemblies_offset = r.u32(); self.referenced_assemblies_size = r.u32()
        self.attributes_info_offset = r.u32(); self.attributes_info_size = r.u32()
        self.attribute_types_offset = r.u32(); self.attribute_types_size = r.u32()
        self.unresolved_virtual_calls_offset = r.u32(); self.unresolved_virtual_calls_size = r.u32()
        self.unresolved_virtual_calls_data_offset = r.u32(); self.unresolved_virtual_calls_data_size = r.u32()
        self.windows_runtime_type_names_offset = r.u32(); self.windows_runtime_type_names_size = r.u32()
        self.exported_type_definitions_offset = r.u32(); self.exported_type_definitions_size = r.u32()
        # strings buffer
        self.strings = self.data[self.string_offset:self.string_offset + self.string_size]
    def s(self, idx):
        end = self.strings.index(b'\0', idx)
        return self.strings[idx:end].decode('utf-8', 'replace')
    def type_defs(self):
        out = []
        base = self.type_definitions_offset
        n = self.type_definitions_size // 0x4C  # TypeDefinition size ~76 bytes in v39
        for i in range(n):
            off = base + i * 0x4C
            name_idx   = struct.unpack_from('<i', self.data, off + 0x00)[0]
            ns_idx     = struct.unpack_from('<i', self.data, off + 0x04)[0]
            byval_ty   = struct.unpack_from('<i', self.data, off + 0x08)[0]
            field_st   = struct.unpack_from('<i', self.data, off + 0x10)[0]
            method_st  = struct.unpack_from('<i', self.data, off + 0x14)[0]
            field_cnt  = struct.unpack_from('<H', self.data, off + 0x18)[0]
            method_cnt = struct.unpack_from('<H', self.data, off + 0x1A)[0]
            out.append({
                'name': self.s(name_idx),
                'namespace': self.s(ns_idx),
                'field_start': field_st, 'field_count': field_cnt,
                'method_start': method_st, 'method_count': method_cnt,
            })
        return out
    def fields(self):
        out = []
        base = self.fields_offset
        n = self.fields_size // 0x0C  # FieldDefinition ~12 bytes
        for i in range(n):
            off = base + i * 0x0C
            name_idx = struct.unpack_from('<i', self.data, off + 0x00)[0]
            type_idx = struct.unpack_from('<i', self.data, off + 0x04)[0]
            token    = struct.unpack_from('<i', self.data, off + 0x08)[0]
            out.append({'name': self.s(name_idx), 'type_index': type_idx, 'token': token})
        return out
    def methods(self):
        out = []
        base = self.methods_offset
        n = self.methods_size // 0x20  # MethodDefinition ~32 bytes
        for i in range(n):
            off = base + i * 0x20
            name_idx   = struct.unpack_from('<i', self.data, off + 0x00)[0]
            decl_type  = struct.unpack_from('<i', self.data, off + 0x04)[0]
            ret_type   = struct.unpack_from('<i', self.data, off + 0x08)[0]
            param_st   = struct.unpack_from('<i', self.data, off + 0x0C)[0]
            token      = struct.unpack_from('<I', self.data, off + 0x18)[0]
            out.append({'name': self.s(name_idx), 'decl_type': decl_type,
                        'ret_type': ret_type, 'token': token})
        return out

def main():
    if len(sys.argv) < 3:
        print("usage: python3 il2cpp_meta.py global-metadata.dat UnityFramework")
        return
    md = Il2CppMetadata(sys.argv[1])
    print(f"metadata v{md.version}, strings {md.string_size} bytes")
    tds = md.type_defs()
    flds = md.fields()
    meths = md.methods()
    print(f"type defs: {len(tds)}, fields: {len(flds)}, methods: {len(meths)}")
    out = open("dump_classes.txt", "w", encoding="utf-8")
    for td in tds:
        out.write(f"class {td['namespace']}.{td['name']} "
                  f"(fields {td['field_start']}..{td['field_start']+td['field_count']}, "
                  f"methods {td['method_start']}..{td['method_start']+td['method_count']})\n")
        for i in range(td['field_count']):
            fi = td['field_start'] + i
            if fi < len(flds):
                f = flds[fi]
                out.write(f"  field {f['name']}  token={f['token']:#x}\n")
        for i in range(td['method_count']):
            mi = td['method_start'] + i
            if mi < len(meths):
                m = meths[mi]
                out.write(f"  method {m['name']}  token={m['token']:#x}\n")
    out.close()
    print("wrote dump_classes.txt")

if __name__ == "__main__":
    main()
