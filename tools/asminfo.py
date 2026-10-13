#!/usr/bin/env python3
"""asminfo.py: print a .NET assembly's identity, target framework and assembly references.

Pure Python (no dotnet in WSL, no third-party module): reads the ECMA-335 metadata tables
of the PE file directly. Used by the Waylith survey (docs/waylith.md) to read what installed
1.7 mods target and reference.

    tools/asminfo.py <file.dll>...        one block per assembly
    tools/asminfo.py --tfm <file.dll>...  one line per assembly: <tfm> <path>
"""
import struct
import sys

# Rows of every table (0x00..0x2C) in ECMA-335 II.22, as column kinds:
# 2/4 fixed sizes, 's' string heap, 'g' guid heap, 'b' blob heap,
# ('t', n) simple index into table n, ('c', name) coded index.
CODED = {
    'TypeDefOrRef': (2, [0x02, 0x01, 0x1B]),
    'HasConstant': (2, [0x04, 0x08, 0x17]),
    'HasCustomAttribute': (5, [0x06, 0x04, 0x01, 0x02, 0x08, 0x09, 0x0A, 0x00, 0x0E, 0x17,
                               0x14, 0x11, 0x1A, 0x1B, 0x20, 0x23, 0x26, 0x27, 0x28, 0x2A,
                               0x2C, 0x2B]),
    'HasFieldMarshal': (1, [0x04, 0x08]),
    'HasDeclSecurity': (2, [0x02, 0x06, 0x20]),
    'MemberRefParent': (3, [0x02, 0x01, 0x1A, 0x06, 0x1B]),
    'HasSemantics': (1, [0x14, 0x17]),
    'MethodDefOrRef': (1, [0x06, 0x0A]),
    'MemberForwarded': (1, [0x04, 0x06]),
    'Implementation': (2, [0x26, 0x23, 0x27]),
    'CustomAttributeType': (3, [None, None, 0x06, 0x0A, None]),
    'ResolutionScope': (2, [0x00, 0x1A, 0x23, 0x01]),
    'TypeOrMethodDef': (1, [0x02, 0x06]),
}
T = lambda n: ('t', n)
C = lambda n: ('c', n)
SCHEMA = {
    0x00: [2, 's', 'g', 'g', 'g'],
    0x01: [C('ResolutionScope'), 's', 's'],
    0x02: [4, 's', 's', C('TypeDefOrRef'), T(0x04), T(0x06)],
    0x03: [T(0x04)],
    0x04: [2, 's', 'b'],
    0x05: [T(0x06)],
    0x06: [4, 2, 2, 's', 'b', T(0x08)],
    0x07: [T(0x08)],
    0x08: [2, 2, 's'],
    0x09: [T(0x02), C('TypeDefOrRef')],
    0x0A: [C('MemberRefParent'), 's', 'b'],
    0x0B: [2, C('HasConstant'), 'b'],
    0x0C: [C('HasCustomAttribute'), C('CustomAttributeType'), 'b'],
    0x0D: [C('HasFieldMarshal'), 'b'],
    0x0E: [2, C('HasDeclSecurity'), 'b'],
    0x0F: [2, 4, T(0x02)],
    0x10: [4, T(0x04)],
    0x11: ['b'],
    0x12: [T(0x02), T(0x14)],
    0x13: [T(0x14)],
    0x14: [2, 's', C('TypeDefOrRef')],
    0x15: [T(0x02), T(0x17)],
    0x16: [T(0x17)],
    0x17: [2, 's', 'b'],
    0x18: [2, T(0x06), C('HasSemantics')],
    0x19: [T(0x02), C('MethodDefOrRef'), C('MethodDefOrRef')],
    0x1A: ['s'],
    0x1B: ['b'],
    0x1C: [2, C('MemberForwarded'), 's', T(0x1A)],
    0x1D: [4, T(0x04)],
    0x1E: [4, 4],
    0x1F: [4],
    0x20: [4, 2, 2, 2, 2, 4, 'b', 's', 's'],
    0x21: [4, T(0x20)],
    0x22: [4, 4, 4, T(0x20)],
    0x23: [2, 2, 2, 2, 4, 'b', 's', 's', 'b'],
    0x24: [4, T(0x23)],
    0x25: [4, 4, 4, T(0x23)],
    0x26: [4, 's', 'b'],
    0x27: [4, 4, 's', 's', C('Implementation')],
    0x28: [4, 4, 's', C('Implementation')],
    0x29: [T(0x02), T(0x02)],
    0x2A: [2, 2, C('TypeOrMethodDef'), 's'],
    0x2B: [C('MethodDefOrRef'), 'b'],
    0x2C: [T(0x2A), C('TypeDefOrRef')],
}


class Assembly:
    def __init__(self, path):
        with open(path, 'rb') as f:
            self.data = data = f.read()
        pe = struct.unpack_from('<I', data, 0x3C)[0]
        if data[pe:pe + 4] != b'PE\0\0':
            raise ValueError('not a PE file')
        nsec = struct.unpack_from('<H', data, pe + 6)[0]
        optsz = struct.unpack_from('<H', data, pe + 20)[0]
        opt = pe + 24
        magic = struct.unpack_from('<H', data, opt)[0]
        dirs = opt + (96 if magic == 0x10B else 112)
        self.sections = []
        sec = opt + optsz
        for i in range(nsec):
            vsize, va, rsize, rptr = struct.unpack_from('<IIII', data, sec + 40 * i + 8)
            self.sections.append((va, max(vsize, rsize), rptr))
        cli_rva = struct.unpack_from('<I', data, dirs + 14 * 8)[0]
        if not cli_rva:
            raise ValueError('not a .NET assembly (no CLI header)')
        cli = self.off(cli_rva)
        md_rva = struct.unpack_from('<I', data, cli + 8)[0]
        md = self.off(md_rva)
        vlen = struct.unpack_from('<I', data, md + 12)[0]
        self.runtime = data[md + 16:md + 16 + vlen].rstrip(b'\0').decode()
        p = md + 16 + vlen + 2
        nstreams = struct.unpack_from('<H', data, p)[0]
        p += 2
        self.streams = {}
        for _ in range(nstreams):
            off, size = struct.unpack_from('<II', data, p)
            p += 8
            end = data.index(b'\0', p)
            name = data[p:end].decode()
            p = (end + 4) & ~3
            self.streams[name] = (md + off, size)
        self.read_tables()

    def off(self, rva):
        for va, size, rptr in self.sections:
            if va <= rva < va + size:
                return rva - va + rptr
        raise ValueError('rva %x outside sections' % rva)

    def read_tables(self):
        d = self.data
        base = self.streams.get('#~', self.streams.get('#-'))[0]
        heaps = d[base + 6]
        self.wide = {'s': 4 if heaps & 1 else 2, 'g': 4 if heaps & 2 else 2, 'b': 4 if heaps & 4 else 2}
        valid = struct.unpack_from('<Q', d, base + 8)[0]
        p = base + 24
        self.rows = {}
        for t in range(64):
            if valid >> t & 1:
                self.rows[t] = struct.unpack_from('<I', d, p)[0]
                p += 4
        if heaps & 0x20:  # extra data (#- streams)
            p += 4
        sizes = {}
        for t in sorted(self.rows):
            sizes[t] = [self.colsize(c) for c in SCHEMA[t]]
        self.tables = {}
        for t in sorted(self.rows):
            rowsize = sum(sizes[t])
            self.tables[t] = (p, rowsize, sizes[t])
            p += rowsize * self.rows[t]

    def colsize(self, c):
        if c in (2, 4):
            return c
        if c in ('s', 'g', 'b'):
            return self.wide[c]
        kind, n = c
        if kind == 't':
            return 2 if self.rows.get(n, 0) < 1 << 16 else 4
        bits, targets = CODED[n]
        biggest = max(self.rows.get(t, 0) for t in targets if t is not None)
        return 2 if biggest < 1 << (16 - bits) else 4

    def row(self, t, i):
        """1-based row i of table t, as a list of raw column values."""
        p, rowsize, sizes = self.tables[t]
        p += rowsize * (i - 1)
        out = []
        for s in sizes:
            out.append(struct.unpack_from('<H' if s == 2 else '<I', self.data, p)[0])
            p += s
        return out

    def rowsof(self, t):
        return [self.row(t, i) for i in range(1, self.rows.get(t, 0) + 1)]

    def string(self, i):
        p = self.streams['#Strings'][0] + i
        return self.data[p:self.data.index(b'\0', p)].decode('utf-8', 'replace')

    def blob(self, i):
        p = self.streams['#Blob'][0] + i
        b = self.data[p]
        if b & 0x80 == 0:
            n, p = b, p + 1
        elif b & 0xC0 == 0x80:
            n, p = (b & 0x3F) << 8 | self.data[p + 1], p + 2
        else:
            n = (b & 0x1F) << 24 | self.data[p + 1] << 16 | self.data[p + 2] << 8 | self.data[p + 3]
            p += 4
        return self.data[p:p + n]

    def identity(self):
        a = self.row(0x20, 1)
        return '%s %d.%d.%d.%d' % (self.string(a[7]), a[1], a[2], a[3], a[4])

    def refs(self):
        return ['%s %d.%d.%d.%d' % (self.string(r[6]), r[0], r[1], r[2], r[3])
                for r in self.rowsof(0x23)]

    def attr_type(self, ctor):
        """Full name of the type declaring a CustomAttribute's constructor (coded index)."""
        tag, idx = ctor & 7, ctor >> 3
        if tag != 3:  # MethodDef: an attribute declared in this assembly
            return None
        parent = self.row(0x0A, idx)[0]
        ptag, pidx = parent & 7, parent >> 3
        if ptag != 1:  # TypeRef
            return None
        tr = self.row(0x01, pidx)
        return self.string(tr[2]) + '.' + self.string(tr[1])

    def tfm(self):
        for parent, ctor, value in self.rowsof(0x0C):
            # parent tag 14 = Assembly (HasCustomAttribute, 5 bits)
            if parent & 0x1F != 14:
                continue
            if self.attr_type(ctor) != 'System.Runtime.Versioning.TargetFrameworkAttribute':
                continue
            b = self.blob(value)
            n = b[2]  # prolog 0x0001, then a SerString (short length assumed)
            return b[3:3 + n].decode()
        return None


def main(argv):
    short = argv[:1] == ['--tfm']
    paths = argv[1:] if short else argv
    if not paths:
        print(__doc__.strip())
        return 2
    rc = 0
    for path in paths:
        try:
            a = Assembly(path)
        except Exception as e:
            print('ERROR %s: %s' % (path, e))
            rc = 1
            continue
        if short:
            print('%s %s' % (a.tfm() or '(none)', path))
            continue
        print(path)
        print('  assembly : %s' % a.identity())
        print('  runtime  : %s' % a.runtime)
        print('  tfm      : %s' % (a.tfm() or '(no TargetFrameworkAttribute)'))
        for r in sorted(a.refs()):
            print('  ref      : %s' % r)
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
