"""Classify the bulk copies by the real calls their headers list (where the guard stops) and weigh them by the
console samples (localized_bulk.txt) against all guest-code samples of the run3/run4 profiles.
Writes out/copy_rules.tsv (address, samples, class, reasons). Optional: a guard log with banjo_hot_bulk_lines
lines ('[hot] bulk reached sub_X on: N compared, M not comparable') as argv[1] for rule 2."""
import collections
import glob
import os
import re
import sys

ROOT = 'D:/ncaa14/ncaa14-nx'
sys.path.insert(0, ROOT + '/tools')
import switch_hot_bulk as shb

SYS = re.compile(r'calls __imp__|REX_QUERY_TIMEBASE|host function|REX_MM_|loadFromHost|storeFromGuest')

bulk = {}
for line in open(ROOT + '/app/src/cpu/hot/localized_bulk.txt', encoding='utf-8'):
    m = re.match(r'([0-9A-F]{8}) (\d+) console samples', line)
    if m:
        bulk[m.group(1)] = int(m.group(2))

rows = {}
for a, n in bulk.items():
    p = f'{ROOT}/app/generated/hot/n_{a}.h'
    reasons = []
    if os.path.isfile(p):
        with open(p, encoding='utf-8', errors='replace') as f:
            inreal = False
            for k, l in enumerate(f):
                if l.startswith('// Real calls'):
                    inreal = True
                    continue
                if inreal:
                    if l.startswith('//   '):
                        reasons.append(l[5:].strip())
                        continue
                    break
                if k > 40:
                    break
    else:
        reasons = ['NO HEADER']
    if any(SYS.search(r) for r in reasons):
        cls = 'sys'          # rule 1: a system or import call (direct or under a callee)
    elif any('indirect call' in r for r in reasons):
        cls = 'indirect'     # stops at an indirect call (its target unknown: may be an import too)
    elif reasons:
        cls = 'other'        # stops at an app hook, a non-generated function, a too-large call tree
    else:
        cls = 'none'         # no real call: every path is compared whole
    rows[a] = (n, cls, reasons)

reach = {}
if len(sys.argv) > 1:
    for l in open(sys.argv[1], encoding='utf-8', errors='replace'):
        m = re.search(r'bulk reached sub_([0-9A-F]{8}) \w+: (\d+) compared, (\d+) not comparable', l)
        if m:
            reach[m.group(1)] = (int(m.group(2)), int(m.group(3)))  # the last line per copy (counts grow)

guest = total = 0
for prof, elf in (('out/hot_profiles/hot_run3.log', 'out/console_pkg/run3/ncaa14-nx.elf'),
                  ('out/hot_profiles/hot_run4.log', 'out/console_pkg/run4/ncaa14-nx.elf')):
    _, per_thread, totals = shb.parse(f'{ROOT}/{prof}', f'{ROOT}/{elf}', 0)
    total += sum(totals.values())
    for th, c in per_thread.items():
        guest += sum(v for (kind, _), v in c.items() if kind != 'host')

alls = sum(bulk.values())
print(f'profiles: {total} samples, {guest} in guest code ({100 * guest / total:.1f}%); the list: {len(bulk)} copies, '
      f'{alls} samples = {100 * alls / guest:.1f}% of guest code')
by = collections.defaultdict(lambda: [0, 0])
for n, cls, _ in rows.values():
    by[cls][0] += 1
    by[cls][1] += n
for cls in ('none', 'other', 'indirect', 'sys'):
    c, s = by[cls]
    print(f'  {cls:9s} {c:5d} copies {s:8d} samples = {100 * s / guest:5.1f}% of guest code')
keep1 = [a for a, (n, cls, _) in rows.items() if cls != 'sys']
s1 = sum(rows[a][0] for a in keep1)
print(f'rule 1 (no system/import call): {len(keep1)} copies, {100 * s1 / guest:.1f}% of guest code')
keepc = [a for a in keep1 if rows[a][1] == 'none']
sc = sum(rows[a][0] for a in keepc)
print(f'no real call at all (whole function compared): {len(keepc)} copies, {100 * sc / guest:.1f}% of guest code')
if reach:
    for name, ks in (('rule 1', keep1), ('no real call', keepc)):
        for need in (1, 100, 1000):
            kk = [a for a in ks if reach.get(a, (0, 0))[0] >= need]
            print(f'{name} + rule 2 (>= {need} whole calls compared): {len(kk)} copies, '
                  f'{100 * sum(rows[a][0] for a in kk) / guest:.1f}% of guest code')
with open(ROOT + '/out/copy_rules.tsv', 'w', encoding='utf-8') as f:
    for a, (n, cls, reasons) in sorted(rows.items(), key=lambda r: -r[1][0]):
        c = reach.get(a)
        f.write(f'{a}\t{n}\t{cls}\t{c[0] if c else ""}\t{c[1] if c else ""}\t{"; ".join(reasons)}\n')
