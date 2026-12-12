"""The 30 Hz loop's ticks a second (game speed = ticks / 30) per capped-play segment of a renut log.
Usage: python speed_segments.py renut_00N.log"""
import re
import sys

seg = None
segs = []
for ln in open(sys.argv[1], encoding="utf-8", errors="replace"):
    t = ln[12:20]
    m = re.search(r"ncaa14_play_frame_cap: the 30 Hz loop at \d+ Hz: (capped at \d+ fps|uncapped) \(change (\d+)\)", ln)
    if m:
        if m.group(1).startswith("capped"):
            seg = {"start": t, "change": m.group(2), "v": []}
            segs.append(seg)
        else:
            if seg is not None:
                seg["end"] = t
            seg = None
        continue
    m = re.search(r"mode 0 at 30 Hz: ([\d.]+) ticks/s", ln)
    if m and seg is not None:
        seg["v"].append(float(m.group(1)))
for s in segs:
    v = s["v"][1:]  # the first window straddles the change
    if not v:
        continue
    mean = sum(v) / len(v)
    srt = sorted(v)
    low = srt[: max(1, len(v) // 10)]
    print(f"change {s['change']} {s['start']}-{s.get('end', 'end')}: {len(v)} windows, mean {mean:.1f} ticks/s = {mean / 30:.2f}x, "
          f"min {srt[0]:.1f}, lowest 10 % {sum(low) / len(low):.1f}, max {srt[-1]:.1f}; windows >= 29: {sum(x >= 29 for x in v)}")
    print("   " + " ".join(f"{x:.0f}" for x in v))
