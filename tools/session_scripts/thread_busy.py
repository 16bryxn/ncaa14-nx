"""Per-thread CPU busy (running minus samples in system calls) per [cpu profile] report."""
import re
import sys

path = sys.argv[1]
first, last = int(sys.argv[2]), int(sys.argv[3])
RE_T = re.compile(r'^  thread (.*): (\d+) samples while running, (\d+) while waiting')
RE_S = re.compile(r'^    system calls in (\d+) samples')
reports = []
cur = None
name = None
with open(path, encoding='utf-8', errors='replace') as f:
    for line in f:
        if line.startswith('[cpu profile]'):
            cur = []
            reports.append(cur)
            continue
        m = RE_T.match(line)
        if m and cur is not None:
            name = m.group(1)
            cur.append([name, int(m.group(2)), int(m.group(3)), 0])
            continue
        m = RE_S.match(line)
        if m and cur:
            cur[-1][3] = int(m.group(1))

print(f'{len(reports)} reports; using {first}..{last}')
acc = {}
totals = []
for i in range(first - 1, last):
    rep = reports[i]
    tot = 0.0
    for idx, (n, run, wait, sc) in enumerate(rep):
        all_ = run + wait
        busy = (run - sc) / all_ if all_ else 0
        key = f'{n} [{idx}]'
        acc.setdefault(key, []).append(busy)
        tot += busy
    totals.append(tot)
    print(f'report {i+1}: threads busy over 10%: {sum(1 for t in rep if (t[1]-t[3])/max(1,t[1]+t[2]) > 0.10)}, '
          f'cores used in all {tot:.2f}')
print('\nmean busy per thread over those reports (top 20):')
rows = sorted(((sum(v) / len(v), k) for k, v in acc.items()), reverse=True)[:20]
for b, k in rows:
    print(f'  {b*100:5.1f}%  {k}')
print(f'cores used in all, mean {sum(totals)/len(totals):.2f}')
