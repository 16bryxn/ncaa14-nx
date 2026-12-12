"""Mean CPU % per thread (rex_profile.log's 10 s blocks) between two times of the log.
Usage: python thread_cpu.py rex_profile.log FROM_BLOCK TO_BLOCK [top]   (blocks of 10 s, from 0)"""
import re
import sys
from collections import defaultdict

path, lo, hi = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
top = int(sys.argv[4]) if len(sys.argv) > 4 else 15
t = None
blocks = 0
cpu = defaultdict(float)
total = 0.0
extra = defaultdict(list)
for ln in open(path, encoding="utf-8", errors="replace"):
    m = re.match(r"==== ([\d.]+) s \|.*?\| game ([\d.]+) fps \| CPU total (\d+)%", ln)
    if m:
        t = blocks_seen = (globals().get("blocks_seen", -1) + 1)
        globals()["blocks_seen"] = t
        if lo <= t <= hi:
            blocks += 1
            total += float(m.group(3))
            extra["fps"].append(float(m.group(2)))
        continue
    if t is None or not (lo <= t <= hi):
        continue
    m = re.match(r'-- thread \d+ "([^"]*)": CPU ([\d.]+)%.*?priority (0x[0-9A-F]+)', ln)
    if m:
        cpu[(m.group(1), m.group(3))] += float(m.group(2))
print(f"{blocks} blocks, CPU total {total / max(blocks, 1):.0f}%, fps {sum(extra['fps']) / max(len(extra['fps']), 1):.1f}")
for (name, prio), v in sorted(cpu.items(), key=lambda kv: -kv[1])[:top]:
    print(f"  {v / blocks:5.1f}%  {name} ({prio})")
