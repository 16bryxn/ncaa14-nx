"""ncaa14-nx (2026-12-11): an original, neutral icon for ncaa14-nx's PC build (app/icon/app.ico): a plain football over field stripes on a
rounded dark square. Drawn here from shapes; no game or publisher artwork. 

    python tools/ncaa14_make_icon.py app/icon/app.ico <preview.png>"""
import sys

from PIL import Image, ImageDraw

S = 1024  # drawn large, scaled down for each icon size
img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# the rounded square: a dark field green
d.rounded_rectangle((32, 32, S - 32, S - 32), radius=200, fill=(22, 74, 44, 255))
# field stripes (alternating shades) and white yard lines, clipped to the square by a mask
stripes = Image.new('RGBA', (S, S), (0, 0, 0, 0))
sd = ImageDraw.Draw(stripes)
for i in range(8):
    if i % 2:
        sd.rectangle((0, i * S // 8, S, (i + 1) * S // 8), fill=(30, 92, 55, 255))
for y in (S // 4, S // 2, 3 * S // 4):
    sd.rectangle((0, y - 10, S, y + 10), fill=(235, 240, 235, 255))
mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((32, 32, S - 32, S - 32), radius=200, fill=255)
img.paste(stripes, (0, 0), Image.composite(stripes.split()[3], Image.new('L', (S, S), 0), mask))

# the ball: a brown ellipse turned 35 degrees, white end bands and laces
ball = Image.new('RGBA', (S, S), (0, 0, 0, 0))
bd = ImageDraw.Draw(ball)
cx, cy, rx, ry = S // 2, S // 2, 380, 225
bd.ellipse((cx - rx - 14, cy - ry - 14, cx + rx + 14, cy + ry + 14), fill=(40, 22, 10, 255))  # outline
bd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(139, 69, 30, 255))
for x in (cx - 255, cx + 255):  # end bands
    bd.rectangle((x - 16, cy - ry, x + 16, cy + ry), fill=(245, 245, 240, 255))
band_mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(band_mask).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
inner = Image.new('RGBA', (S, S), (0, 0, 0, 0))
inner.paste(ball, (0, 0), band_mask)
outline_only = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(outline_only).ellipse((cx - rx - 14, cy - ry - 14, cx + rx + 14, cy + ry + 14), fill=(40, 22, 10, 255))
outline_only.alpha_composite(inner)
ld = ImageDraw.Draw(outline_only)
ld.rectangle((cx - 150, cy - 14, cx + 150, cy + 14), fill=(250, 250, 245, 255))  # the seam
for k in range(-2, 3):  # the laces
    x = cx + k * 60
    ld.rectangle((x - 12, cy - 50, x + 12, cy + 50), fill=(250, 250, 245, 255))
ball = outline_only.rotate(35, resample=Image.BICUBIC, center=(cx, cy))
# a soft shadow
shadow = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(shadow).ellipse((cx - rx + 40, cy - ry + 70, cx + rx + 40, cy + ry + 70), fill=(0, 0, 0, 90))
shadow = shadow.rotate(35, resample=Image.BICUBIC, center=(cx, cy))
img.alpha_composite(shadow)
img.alpha_composite(ball)

sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)]
big = img.resize((256, 256), Image.LANCZOS)
big.save(sys.argv[1], format='ICO', sizes=sizes)
big.save(sys.argv[2])
print('written', sys.argv[1], sizes)
