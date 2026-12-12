"""Per 10 s window of a renut log: the frame pacing's 99th percentile and longest frames, the render thread's longest,
the readback MB, new pipelines and slow file reads in the same window; the worst windows of a time range first.
Usage: python -I stutter_windows.py LOG [HH:MM:SS-HH:MM:SS ...]"""
import re
import sys

log = sys.argv[1]
ranges = [r.split('-') for r in sys.argv[2:]]
TS = re.compile(r'^\[\d{4}-\d\d-\d\d (\d\d:\d\d:\d\d)')
rows, slow, readback, pipes = [], [], {}, []
for line in open(log, encoding='utf-8', errors='replace'):
    m = TS.match(line)
    if not m:
        continue
    t = m.group(1)
    if ranges and not any(a <= t <= b for a, b in ranges):
        continue
    if 'frame pacing (blur-nx' in line:
        p = re.search(r'percentiles ([\d.]+) / ([\d.]+) / ([\d.]+) / ([\d.]+) ms, the longest ([\d.]+) ms', line)
        r = re.search(r'render thread busy: mean ([\d.]+), 99th ([\d.]+), longest ([\d.]+) ms', line)
        f = re.search(r'(\d+) game frames, mean ([\d.]+) ms', line)
        if p and r and f:
            rows.append(dict(t=t, frames=int(f.group(1)), p50=float(p.group(1)), p99=float(p.group(3)),
                             longest=float(p.group(5)), rlong=float(r.group(3)), r99=float(r.group(2))))
    elif 'the longest' in line and 'waits by' not in line and rows and 'at ' in line and 'render' in line:
        rows[-1].setdefault('detail', line.split('):', 1)[-1].strip()[:260])
    elif 'resolve readback bytes' in line:
        mb = re.search(r'([\d.]+) MB in the last', line)
        if mb:
            readback[t] = float(mb.group(1))
    elif '[io] SLOW' in line:
        slow.append(t)
    elif re.search(r'pipeline', line, re.I) and re.search(r'creat|built|compil', line, re.I) and 'pipelines built off' not in line and 'pipelines built (' not in line:
        pipes.append((t, line[60:200].strip()))


def near(t, ts, span=10):
    h, m, s = map(int, t.split(':'))
    x = h * 3600 + m * 60 + s
    out = []
    for u in ts:
        hh, mm, ss = map(int, u.split(':'))
        y = hh * 3600 + mm * 60 + ss
        if x - span < y <= x:
            out.append(u)
    return out


if not rows:
    print('no frame pacing lines')
    sys.exit()
print(f'{len(rows)} windows; frames over 50 ms are stutters at a 30 fps cap')
worst = sorted(rows, key=lambda r: -r['p99'])[:12]
for r in worst:
    rb = [readback[u] for u in near(r['t'], readback.keys())]
    print(f"{r['t']}: {r['frames']} frames, p50 {r['p50']:.1f}, p99 {r['p99']:.1f}, longest {r['longest']:.1f} ms; "
          f"render 99th {r['r99']:.1f} longest {r['rlong']:.1f}; readback {rb[0] if rb else 0:.0f} MB; "
          f"slow reads {len(near(r['t'], slow))}")
    if 'detail' in r:
        print('    ' + r['detail'][:250])
p99s = sorted(r['p99'] for r in rows)
print(f"p99 over windows: median {p99s[len(p99s)//2]:.1f}, worst {p99s[-1]:.1f}; windows with p99 > 50 ms: "
      f"{sum(1 for x in p99s if x > 50)} of {len(p99s)}")
print(f'pipeline lines: {len(pipes)}', pipes[:3])
