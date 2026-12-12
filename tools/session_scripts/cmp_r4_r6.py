"""Per-tick cost of the NCAA sim thread: run 4 launch 1 (no copies) against run 6 boot 1 (946 copies, in place).
Usage: python cmp_r4_r6.py on_list.txt r4_full_b1.txt R4_RENUT_LOG r4_start r4_t0 r4_t1 r6_full_b1.txt R6_RENUT_LOG r6_start r6_t0 r6_t1
times are seconds from process start (block range); start is HH:MM:SS of the log's first line."""
import re, sys
from datetime import datetime

def ticks(log, start, t0, t1):
    st = datetime.strptime(start, "%H:%M:%S")
    tot = 0.0; n = 0
    for line in open(log, encoding="utf-8", errors="replace"):
        if "game loops (ncaa14_loop_report" not in line: continue
        ts = datetime.strptime(line[12:20], "%H:%M:%S")
        sec = (ts - st).total_seconds()
        if sec - 10 < t0 - 1 or sec > t1 + 1: continue
        m = re.findall(r"mode \d at (\d+) Hz: ([\d.]+) ticks/s", line)
        tot += float(m[2][1]) * 10; n += 1
    return tot, n

def sim(path):
    out = {}; p = False
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("thread NCAA sim:"): p = True; continue
        if p and (line.startswith("thread ") or "in system calls" in line): break
        if not p: continue
        parts = line.split(None, 2)
        if len(parts) < 3: continue
        try: n = int(parts[1])
        except ValueError: continue
        name = parts[2].strip()
        m = re.search(r"n_([0-9A-F]{8})::f_sub", name) or re.search(r"sub_([0-9A-F]{8})", name)
        if m: key = m.group(1)
        elif re.search(r"svc|condvar|__wrap|mutex", name): key = "SYS"
        else: key = "RT:" + name[:60]
        out[key] = out.get(key, 0) + n
    return out

a = sys.argv
on = set(l.strip() for l in open(a[1]) if l.strip())
r4 = sim(a[2]); r4t, r4n = ticks(a[3], a[4], float(a[5]), float(a[6]))
r6 = sim(a[7]); r6t, r6n = ticks(a[8], a[9], float(a[10]), float(a[11]))
print(f"run4: {r4t:.0f} ticks in {r4n} windows; run6: {r6t:.0f} ticks in {r6n} windows")
def grp(d):
    g = {"on": 0, "off": 0, "sys": 0, "rt": 0}
    for k, v in d.items():
        if k == "SYS": g["sys"] += v
        elif k.startswith("RT:"): g["rt"] += v
        elif k in on: g["on"] += v
        else: g["off"] += v
    return g
g4, g6 = grp(r4), grp(r6)
print("group      run4 ms/tick  run6 ms/tick  ratio")
for k in ("on", "off", "sys", "rt"):
    x = g4[k] * 2 / r4t; y = g6[k] * 2 / r6t
    print(f"{k:8s} {x:12.2f} {y:13.2f}  {y / x if x else 0:5.2f}")
x = sum(g4.values()) * 2 / r4t; y = sum(g6.values()) * 2 / r6t
print(f"{'all':8s} {x:12.2f} {y:13.2f}  {y / x:5.2f}")
print("\nhottest ON functions (ms per tick, run4 -> run6):")
rows = sorted(((r4.get(k, 0), k) for k in on), reverse=True)[:25]
for v, k in rows:
    print(f"  sub_{k}  {v * 2 / r4t:6.3f} -> {r6.get(k, 0) * 2 / r6t:6.3f}")
