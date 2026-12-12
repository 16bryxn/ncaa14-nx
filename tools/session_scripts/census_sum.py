"""Adds up the loop-timer census lines of the capped-play windows of a renut log (the simulation's thread and the others).
Usage: python census_sum.py renut_00N.log"""
import re, sys

lines = open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
on = False; skip = 0
tot = {}
tb = []
num = r"([\d.]+)"
for ln in lines:
    if "capped at 30 fps" in ln:
        on = True; skip = 2; continue
    if re.search(r"uncapped \(change [3-9]", ln):
        on = False
    if not on:
        continue
    if "time base (ncaa14_timer_census)" in ln:
        if skip > 0:
            skip -= 1; continue
        m = re.search(r"\(([\d.]+)x real time\)", ln)
        if m: tb.append(float(m.group(1)))
        continue
    m = re.search(r"loop timer waits \((.+?)\), ([\d.]+) s, (.+?): (\d+) calls \([\d.]+/s\), ([\d.]+) ms in them a second "
                  r"\(mean (\d+) us, longest (\d+) us; mean time to go (\d+) us\); (\d+) sleeps asked ([\d.]+) ms in all, "
                  r"took ([\d.]+) ms \(late (-?\d+) us a sleep\); (\d+) yields took ([\d.]+) ms; guest time over host time "
                  r"in them ([\d.]+)(; the gate's \+12 set in (\d+) of them)?; each call's host time \(us\) (.*); each "
                  r"sleeping call's lateness \(us\) (.*)$", ln)
    if not m:
        continue
    who, s, k = m.group(1), float(m.group(2)), m.group(3)
    t = tot.setdefault((who, k), dict(s=0, calls=0, ms=0.0, sleeps=0, asked=0.0, took=0.0, yields=0, ytook=0.0,
                                      gate=0, longest=0, hist=[0] * 10, late=[0] * 10, togo=0.0))
    calls = int(m.group(4))
    t["s"] += s; t["calls"] += calls; t["ms"] += float(m.group(5)) * s
    t["longest"] = max(t["longest"], int(m.group(7))); t["togo"] += int(m.group(8)) * calls
    t["sleeps"] += int(m.group(9)); t["asked"] += float(m.group(10)); t["took"] += float(m.group(11))
    t["yields"] += int(m.group(13)); t["ytook"] += float(m.group(14))
    if m.group(17): t["gate"] += int(m.group(17))
    for i, v in enumerate(re.findall(r": (\d+)", m.group(18))): t["hist"][i] += int(v)
    for i, v in enumerate(re.findall(r": (\d+)", m.group(19))): t["late"][i] += int(v)
if tb:
    print(f"time base: {len(tb)} windows, guest/real {min(tb):.4f}-{max(tb):.4f}")
names = ["<0.1", "<0.5", "<1", "<1.5", "<2", "<3", "<5", "<10", "<20", ">=20"]
for (who, k), t in sorted(tot.items()):
    secs = t["s"] / 1 if t["s"] else 1
    windows = t["s"] / 10.0
    print(f"\n{who} | {k}: {t['calls']} calls in {windows:.0f} windows ({t['calls'] / t['s']:.1f}/s), "
          f"{t['ms'] / t['s']:.1f} ms a second in them, longest {t['longest']} us, mean to go "
          f"{t['togo'] / max(t['calls'], 1):.0f} us")
    if t["sleeps"]:
        print(f"   sleeps {t['sleeps']}: asked {t['asked']:.0f} ms, took {t['took']:.0f} ms "
              f"({t['took'] / max(t['asked'], 1e-9):.2f}x; late {1000 * (t['took'] - t['asked']) / t['sleeps']:.0f} us each)")
    if t["yields"]:
        print(f"   yields {t['yields']}: took {t['ytook']:.0f} ms ({1000 * t['ytook'] / t['yields']:.0f} us each)")
    if t["gate"]:
        print(f"   gate +12 set in {t['gate']} refusals")
    print("   call time (ms): " + ", ".join(f"{n}: {v}" for n, v in zip(names, t["hist"]) if v))
    if any(t["late"]):
        print("   lateness (ms): " + ", ".join(f"{n}: {v}" for n, v in zip(names, t["late"]) if v))
