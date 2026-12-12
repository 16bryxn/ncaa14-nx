"""grid.py OUT RUNS_ROOT SEC1,SEC2,... RUN1 RUN2 ...: a row per run, the captures nearest each second, labelled."""
import os, re, sys
from PIL import Image, ImageDraw

out, root, secs = sys.argv[1], sys.argv[2], [int(s) for s in sys.argv[3].split(',')]
runs = sys.argv[4:]
W, H = 480, 270
sheet = Image.new('RGB', (W * len(secs), H * len(runs)), 'black')
d = ImageDraw.Draw(sheet)
for ri, run in enumerate(runs):
    folder = os.path.join(root, run)
    caps = []
    for f in os.listdir(folder):
        m = re.match(r'captura_\d+_(\d+)s\.png$', f)
        if m:
            caps.append((int(m.group(1)), f))
    caps.sort()
    for si, want in enumerate(secs):
        if not caps:
            continue
        t, f = min(caps, key=lambda c: abs(c[0] - want))
        im = Image.open(os.path.join(folder, f)).convert('RGB').resize((W, H))
        x, y = si * W, ri * H
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 150, y + 14], fill='black')
        d.text((x + 3, y + 2), '%s %ds' % (run, t), fill='yellow')
sheet.save(out)
print('ok', len(runs), 'rows')
