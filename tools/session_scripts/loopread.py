import re, sys
# Pair each "[ncaa14] game loops" line with the 10 s "[renut] 10.0 s: N game frames (F fps), render thread busy R ms,
# GPU G ms" line before it.
fr = re.compile(r'\[renut\] [\d.]+ s: (\d+) game frames \(([\d.]+) fps\), render thread busy ([\d.]+) ms a frame.*?GPU ([\d.]+) ms a frame')
lp = re.compile(r'mode (\d) at (\d+) Hz: ([\d.]+) ticks/s, dt ([\d.]+) ms')
last = None
print('time      fps   rend  gpu | sim60  rend65  g30  e60 | speed')
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = fr.search(line)
    if m:
        last = (line[12:20], float(m.group(2)), float(m.group(3)), float(m.group(4)))
        continue
    if 'game loops' in line:
        v = lp.findall(line)
        t = [float(x[2]) for x in v]
        if last and len(t) == 4:
            print(f'{last[0]} {last[1]:5.1f} {last[2]:5.1f} {last[3]:5.1f} | {t[0]:5.1f} {t[1]:6.1f} {t[2]:5.1f} {t[3]:5.1f} | {t[2]/30:4.2f}x')
