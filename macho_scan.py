#!/usr/bin/env python3
"""macho_scan.py — read classes/methods/strings/symbols from a Mach-O dylib.
Usage: python3 macho_scan.py <path-to.dylib> [--json out.json]
"""
import struct, sys, json

MH_MAGIC_64 = 0xfeedfacf
LC_SEGMENT_64 = 0x19
LC_SYMTAB = 0x02

def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]
def cstr(b, o):
    e = b.index(0, o)
    return b[o:e].decode('utf-8', 'replace')

def parse(path):
    data = open(path, 'rb').read()
    if u32(data, 0) != MH_MAGIC_64:
        raise SystemExit("not a 64-bit Mach-O")
    ncmds = u32(data, 16)
    sizeofcmds = u32(data, 20)
    off = 32
    sections = {}
    symtab = None
    segs = []
    for _ in range(ncmds):
        cmd = u32(data, off)
        cmdsize = u32(data, off + 4)
        if cmd == LC_SEGMENT_64:
            segname = data[off+8:off+24].rstrip(b'\0').decode()
            nsects = u32(data, off + 64)
            so = off + 72
            for _ in range(nsects):
                sname = data[so:so+16].rstrip(b'\0').decode()
                addr = u64(data, so + 32)
                size = u64(data, so + 40)
                foff = u32(data, so + 48)
                segs.append((segname, sname, addr, size, foff))
                sections.setdefault(sname, []).append((addr, size, foff))
                so += 80
        elif cmd == LC_SYMTAB:
            symtab = {
                'symoff': u32(data, off + 8),
                'nsyms': u32(data, off + 12),
                'stroff': u32(data, off + 16),
                'strsize': u32(data, off + 20),
            }
        off += cmdsize

    # collect cstring table slices
    out = {
        'file': path,
        'size': len(data),
        'sections': {k: [(a, s) for a, s, _ in v] for k, v in sections.items()},
        'classes': [],
        'methods': [],
        'methtypes': [],
        'cstrings': [],
        'symbols': [],
        'cfstrings': [],
    }

    def read_table(name, sep=b'\0'):
        items = []
        for addr, size, foff in sections.get(name, []):
            chunk = data[foff:foff+size]
            parts = chunk.split(sep)
            for p in parts:
                if p:
                    items.append(p.decode('utf-8', 'replace'))
        return items

    # class names: null-separated, each is "Class" or "_TtC..." etc
    out['classes'] = read_table('__objc_classname')
    out['methods'] = read_table('__objc_methname')
    out['methtypes'] = read_table('__objc_methtype')
    out['cstrings'] = read_table('__cstring')

    # cfstrings: each is a struct {isa, flags, ptr_to_cstr, len, ...}
    # ptr_to_cstr is a VM addr into __cstring; resolve via segment base
    # find __TEXT vmaddr
    text_base = next((a for s, n, a, z, f in segs if s == '__TEXT'), 0)
    cstr_base = sections.get('__cstring', [(0,0,0)])[0][0]
    for addr, size, foff in sections.get('__cfstring', []):
        # 32 bytes per struct on arm64 (isa+flags+ptr+len+hash+...)
        n = size // 32
        for i in range(n):
            o = foff + i * 32
            ptr = u64(data, o + 16)
            length = u64(data, o + 24)
            if ptr >= cstr_base:
                rel = ptr - cstr_base + sections['__cstring'][0][2]
                try:
                    s = cstr(data, rel)
                    out['cfstrings'].append(s)
                except Exception:
                    pass

    # symbols
    if symtab:
        for i in range(symtab['nsyms']):
            so = symtab['symoff'] + i * 16
            n_strx = u32(data, so)
            n_type = data[so + 4]
            n_sect = data[so + 5]
            n_desc = struct.unpack_from('<H', data, so + 6)[0]
            n_value = u64(data, so + 8)
            if n_strx == 0:
                continue
            name = cstr(data, symtab['stroff'] + n_strx)
            if not name:
                continue
            kind = 'ext' if (n_type & 0x01) else 'loc'
            if (n_type & 0x0e) == 0x0e:
                kind = 'sect'
            out['symbols'].append({
                'name': name, 'type': kind, 'sect': n_sect,
                'addr': n_value, 'desc': n_desc,
            })

    return out

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    jout = None
    if '--json' in sys.argv:
        jout = sys.argv[sys.argv.index('--json') + 1]
    r = parse(path)

    print(f"== {r['file']}  ({r['size']} bytes) ==\n")
    print("-- sections --")
    for k, v in sorted(r['sections'].items()):
        for a, s in v:
            print(f"  {k:24s} addr=0x{a:x}  size=0x{s:x}")

    print(f"\n-- classes ({len(r['classes'])}) --")
    for c in r['classes']:
        print(f"  {c}")

    print(f"\n-- methods ({len(r['methods'])}) --")
    for m in r['methods'][:500]:
        print(f"  {m}")
    if len(r['methods']) > 500:
        print(f"  ... ({len(r['methods'])-500} more)")

    print(f"\n-- cstrings ({len(r['cstrings'])}) --")
    for s in r['cstrings'][:200]:
        print(f"  {s!r}")

    print(f"\n-- cfstrings ({len(r['cfstrings'])}) --")
    for s in r['cfstrings'][:200]:
        print(f"  {s!r}")

    print(f"\n-- symbols ({len(r['symbols'])}) --")
    for s in r['symbols']:
        if s['type'] == 'ext':
            print(f"  [ext] 0x{s['addr']:x}  {s['name']}")
    print("  ... local+sect symbols suppressed; use --json for all")

    if jout:
        with open(jout, 'w') as f:
            json.dump(r, f, indent=2)
        print(f"\n[wrote {jout}]")

if __name__ == '__main__':
    main()
