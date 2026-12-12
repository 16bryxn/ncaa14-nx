"""Name ELF offsets: sym.py <nm -n output file> <offset> [offset...]  (offsets from the image start, hex)."""
import bisect
import re
import sys

syms = []
with open(sys.argv[1], encoding='utf-8', errors='replace') as f:
    for line in f:
        m = re.match(r'^([0-9a-fA-F]+) [tTwW] (\S+)', line)
        if m:
            syms.append((int(m.group(1), 16), m.group(2)))
syms.sort()
addrs = [a for a, _ in syms]
base = addrs[0] if addrs else 0
for arg in sys.argv[2:]:
    off = int(arg.lstrip('+'), 16)
    # nm addresses of a PIE start at 0; the offsets are from the image start
    i = bisect.bisect_right(addrs, off) - 1
    name = syms[i][1] if i >= 0 else '?'
    print(f'{arg} {name}+0x{off - syms[i][0]:x}' if i >= 0 else f'{arg} ?')
