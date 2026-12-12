"""List the files inside Xbox 360 STFS packages (CON/LIVE/PIRS). Usage: python -I stfs_list.py PACKAGE..."""
import struct
import sys


def block_number(n, sex):
    r = (((n + 0xAA) // 0xAA) << sex) + n
    if n < 0xAA:
        return r
    if n < 0x70E4:
        return r + (((n + 0x70E4) // 0x70E4) << sex)
    return (1 << sex) + r + (((n + 0x70E4) // 0x70E4) << sex)


def list_files(path):
    with open(path, 'rb') as f:
        d = f.read()
    header_size = struct.unpack('>I', d[0x340:0x344])[0]
    base = (header_size + 0xFFF) & 0xFFFFF000
    sep = d[0x37B]
    sex = (~sep) & 1
    count = struct.unpack('<H', d[0x37C:0x37E])[0]
    start = int.from_bytes(d[0x37E:0x381], 'little')
    entries = []
    for i in range(count):
        off = (block_number(start + i, sex) << 12) + base
        blk = d[off:off + 0x1000]
        for e in range(0, 0x1000, 0x40):
            ent = blk[e:e + 0x40]
            flags = ent[0x28]
            ln = flags & 0x3F
            if ln == 0:
                continue
            name = ent[:ln].decode('ascii', 'replace')
            parent = struct.unpack('>h', ent[0x32:0x34])[0]
            size = struct.unpack('>I', ent[0x34:0x38])[0]
            entries.append((name, bool(flags & 0x80), parent, size))
    return entries


for p in sys.argv[1:]:
    ents = list_files(p)
    def full(i):
        n, _, parent, _ = ents[i]
        return n if parent < 0 or parent >= len(ents) else full(parent) + '/' + n
    print('==', p)
    for i, (n, is_dir, parent, size) in enumerate(ents):
        if not is_dir:
            print(f'   {size:>10}  {full(i)}')
