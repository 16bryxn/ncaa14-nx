"""List the recompiled functions that read the time base, with the float constants loaded in them."""
import glob
import re
import struct
import sys

RE_F = re.compile(r'^DEFINE_REX_FUNC\((sub_[0-9A-F]+)\)')
RE_C = re.compile(r'REX_RO_U32\(0x[0-9A-F]+, 0x([0-9A-F]{8})\)')
out = []
for path in sorted(glob.glob(sys.argv[1] + '/renut_recomp.*.cpp')):
    name, body, tb = None, [], 0
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            m = RE_F.match(line)
            if m:
                if name and tb:
                    out.append((name, tb, body))
                name, body, tb = m.group(1), [], 0
                continue
            if 'REX_QUERY_TIMEBASE' in line:
                tb += 1
            for c in RE_C.findall(line):
                v = struct.unpack('>f', bytes.fromhex(c))[0]
                body.append(v)
    if name and tb:
        out.append((name, tb, body))
for name, tb, consts in out:
    cs = sorted(set(round(c, 6) for c in consts))
    print(name, tb, ' '.join(f'{c:g}' for c in cs[:14]))
