"""banjo_profiler.log ([cpu profile] blocks, "+0xOFF xN" code lines per thread) -> the SDK sampler's rex_profile.log
form that tools/switch_hot_bulk.py reads ("==== T s | mode: ...", '-- thread N "NAME": CPU 0%', "pc image+0xOFF xN").
Only the listed report numbers (1-based) are kept.

python banjo2rex.py IN OUT REPORTS     (REPORTS like 3-10,13-18)
"""
import re
import sys

src, dst, spec = sys.argv[1], sys.argv[2], sys.argv[3]
keep = set()
for part in spec.split(','):
    a, _, b = part.partition('-')
    keep.update(range(int(a), int(b or a) + 1))
code = re.compile(r'^\s+([0-9.]+)%\s+\+0x([0-9a-f]+) x(\d+)')
thread = re.compile(r'^  thread (.*?): \d+ samples')
out = []
report = 0
tid = 0
for line in open(src, encoding='utf-8', errors='replace'):
    if line.startswith('[cpu profile]'):
        report += 1
        if report in keep:
            out.append(f'==== {report * 30.0:.1f} s | mode: normal | game 0.0 fps | CPU total 0%\n')
        continue
    if report not in keep:
        continue
    m = thread.match(line)
    if m:
        tid += 1
        out.append(f'-- thread {tid} "{m.group(1)}": CPU 0.0% | priority 0x3B\n')
        continue
    m = code.match(line)
    if m:
        out.append(f'     {m.group(1)}%  pc image+0x{m.group(2)} x{m.group(3)}\n')
open(dst, 'w', encoding='utf-8').write(''.join(out))
print(dst, report, 'reports read,', len(keep & set(range(1, report + 1))), 'kept,', len(out), 'lines')
