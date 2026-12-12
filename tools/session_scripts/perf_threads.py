"""Per 10 s block of rex_profile.log: fps, CPU total and the busiest threads (their CPU %)."""
import re
import sys

RE_H = re.compile(r'^==== ([0-9.]+) s \| mode: (\w+) \| game ([0-9.]+) fps \| CPU total (\d+)%')
RE_T = re.compile(r'^-- thread (\d+) "(.*?)": CPU ([0-9.]+)% \| priority (0x[0-9A-F]+), preferred core (-?\d+), mask (0x[0-9a-f]+)')
blocks = []
with open(sys.argv[1], encoding='utf-8', errors='replace') as f:
    for line in f:
        m = RE_H.match(line)
        if m:
            blocks.append({'fps': float(m.group(3)), 'cpu': int(m.group(4)), 't': []})
            continue
        m = RE_T.match(line)
        if m and blocks:
            blocks[-1]['t'].append((float(m.group(3)), m.group(2), m.group(1), m.group(5), m.group(6)))
top = int(sys.argv[2]) if len(sys.argv) > 2 else 8
for i, b in enumerate(blocks):
    ts = sorted(b['t'], reverse=True)
    busy = sum(1 for t in ts if t[0] >= 10.0)
    s = ', '.join(f'{n}#{tid} {c:.0f}%' for c, n, tid, core, mask in ts[:top])
    print(f'{i:3d} {b["fps"]:5.1f} fps cpu {b["cpu"]:3d}% thr>=10%: {busy:2d} | {s}')
