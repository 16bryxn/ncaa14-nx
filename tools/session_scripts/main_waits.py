"""From switch-cpu-profile.py outputs (one per report): the "main" thread's time split.
main_waits.py prof_rN.txt ...  -> per report: % running work, % in Swap's frames-ahead wait, % in fence waits
(LockResource/BlockOnFence), % spinning in the game's own waits (sub_82488530), % blocked (waiting samples)."""
import re
import sys

RE_T = re.compile(r'^thread (.*?): (\d+) samples running \((\d+)% of its samples\)')
RE_SC = re.compile(r'^  in system calls in (\d+) samples')
RE_W = re.compile(r'^\s+([0-9.]+)%\s+(.*)$')
for path in sys.argv[1:]:
    cur = None
    res = {}
    with open(path, encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    i = 0
    while i < len(lines):
        m = RE_T.match(lines[i])
        if m:
            cur = m.group(1)
            run, pct = int(m.group(2)), int(m.group(3))
            total = run * 100 / max(pct, 1)
            res[cur] = {'run': run, 'total': total, 'sc': 0, 'swap': 0, 'fence': 0, 'spin': 0, 'sleep': 0}
            i += 1
            continue
        m = RE_SC.match(lines[i])
        if m and cur:
            sc = int(m.group(1))
            res[cur]['sc'] = sc
            j = i + 1
            while j < len(lines) and RE_W.match(lines[j]):
                w = RE_W.match(lines[j])
                p, text = float(w.group(1)) / 100 * sc, w.group(2)
                if 'QueueFrame' in text:
                    res[cur]['swap'] += p
                elif 'BlockOnFence' in text or 'WaitForFenceProgress' in text:
                    res[cur]['fence'] += p
                elif 'sub_82488530' in text or 'sub_82A21FC0' in text:
                    res[cur]['spin'] += p
                elif 'KeDelayExecutionThread' in text:
                    res[cur]['sleep'] += p
                j += 1
            i = j
            continue
        i += 1
    name = re.search(r'prof_r(\d+)', path).group(1)
    for t in ('main',):
        r = res.get(t)
        if not r:
            continue
        T = r['total']
        work = (r['run'] - r['sc']) / T * 100
        print(f'report {name:>2} {t}: work {work:4.1f}%  blocked {100 - r["run"] / T * 100:4.1f}%  swap wait '
              f'{r["swap"] / T * 100:4.1f}%  fence wait {r["fence"] / T * 100:4.1f}%  spin {r["spin"] / T * 100:4.1f}%  '
              f'other syscalls {(r["sc"] - r["swap"] - r["fence"] - r["spin"] - r["sleep"]) / T * 100:4.1f}%')
