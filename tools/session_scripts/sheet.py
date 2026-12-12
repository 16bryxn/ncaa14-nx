"""Contact sheet of run captures: python sheet.py <run folder> <out.png> [first] [last] (capture numbers, 1-based)."""
import glob, os, sys
from PIL import Image, ImageDraw

files = sorted(glob.glob(os.path.join(sys.argv[1], 'captura_*.png')))
first = int(sys.argv[3]) if len(sys.argv) > 3 else 1
last = int(sys.argv[4]) if len(sys.argv) > 4 else len(files)
files = files[first - 1:last]
cols, tw, th = 4, 400, 225
rows = (len(files) + cols - 1) // cols
sheet = Image.new('RGB', (cols * tw, rows * th), 'black')
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(f).convert('RGB').resize((tw, th))
    x, y = (i % cols) * tw, (i // cols) * th
    sheet.paste(im, (x, y))
    label = os.path.basename(f).split('_')[-1].replace('.png', '')
    d.rectangle([x, y, x + 52, y + 16], fill='black')
    d.text((x + 3, y + 2), label, fill='yellow')
sheet.save(sys.argv[2])
print(len(files), 'captures')
