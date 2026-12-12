"""dxt5_tiled.py IN.bin WIDTH HEIGHT OUT.png [IN2.bin]: decode a Xenos tiled DXT5 (k_DXT4_5) base level, 16-bit
big-endian words, to RGBA and an alpha view side by side. With IN2: also the blocks that differ between the two."""
import struct, sys
from PIL import Image


def tiled_offset(x, y, width_blocks, log2_bpp):  # Xenia's texture_address::Tiled2D (bytes)
    aligned_width = (width_blocks + 31) & ~31
    macro = ((x >> 5) + (y >> 5) * (aligned_width >> 5)) << (log2_bpp + 7)
    micro = ((x & 7) + ((y & 0xE) << 2)) << log2_bpp
    offset = macro + ((micro & ~0xF) << 1) + (micro & 0xF) + ((y & 1) << 4)
    return (((offset & ~0x1FF) << 3) + ((y & 16) << 7) + ((offset & 0x1C0) << 2) +
            (((((y & 8) >> 2) + (x >> 3)) & 3) << 6) + (offset & 0x3F))


def swap16(b):
    return b''.join(b[i + 1:i + 2] + b[i:i + 1] for i in range(0, len(b), 2))


def rgb565(c):
    return ((c >> 11) & 31) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31


def decode_block(blk):
    a0, a1 = blk[0], blk[1]
    abits = int.from_bytes(blk[2:8], 'little')
    alphas = [a0, a1] + ([(a0 * (7 - i) + a1 * i) // 7 for i in range(1, 7)] if a0 > a1 else
                         [(a0 * (5 - i) + a1 * i) // 5 for i in range(1, 5)] + [0, 255])
    c0, c1 = struct.unpack('<HH', blk[8:12])
    cbits = struct.unpack('<I', blk[12:16])[0]
    p0, p1 = rgb565(c0), rgb565(c1)
    cols = [p0, p1, tuple((2 * a + b) // 3 for a, b in zip(p0, p1)), tuple((a + 2 * b) // 3 for a, b in zip(p0, p1))]
    out = []
    for i in range(16):
        r, g, b = cols[(cbits >> (2 * i)) & 3]
        out.append((r, g, b, alphas[(abits >> (3 * i)) & 7]))
    return out


def blocks(path, w, h):
    data = open(path, 'rb').read()
    bw, bh = (w + 3) // 4, (h + 3) // 4
    res = {}
    for by in range(bh):
        for bx in range(bw):
            o = tiled_offset(bx, by, bw, 4)
            res[(bx, by)] = swap16(data[o:o + 16])
    return res


def image(bl, w, h):
    im = Image.new('RGBA', (w, h))
    px = im.load()
    for (bx, by), blk in bl.items():
        if len(blk) < 16:
            continue
        for i, c in enumerate(decode_block(blk)):
            x, y = bx * 4 + (i & 3), by * 4 + (i >> 2)
            if x < w and y < h:
                px[x, y] = c
    return im


inp, w, h, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
b1 = blocks(inp, w, h)
views = []
for bl in [b1] + ([blocks(sys.argv[5], w, h)] if len(sys.argv) > 5 else []):
    im = image(bl, w, h)
    views += [im.convert('RGB'), im.getchannel('A').convert('RGB')]
if len(sys.argv) > 5:
    b2 = blocks(sys.argv[5], w, h)
    diff = Image.new('RGB', (w, h))
    n = 0
    for k in b1:
        if b1[k] != b2[k]:
            n += 1
            for i in range(16):
                diff.putpixel((k[0] * 4 + (i & 3), k[1] * 4 + (i >> 2)), (255, 0, 0))
    print('blocks differing:', n, 'of', len(b1))
    views.append(diff)
sheet = Image.new('RGB', (w * len(views), h))
for i, v in enumerate(views):
    sheet.paste(v, (i * w, 0))
sheet.save(out)
print('ok')
