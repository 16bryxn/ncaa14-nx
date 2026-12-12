"""List stw/stwx-free D-form stores with a given displacement, with the containing function (from .pdata-less
heuristic: nearest preceding mflr r12 / function start in renut_init.cpp's table).
usage: python -I disp_stores.py image.bin init.cpp 13072 [13068 ...]"""
import bisect, re, struct, sys

img = open(sys.argv[1], 'rb').read()
starts = sorted(int(m.group(1), 16) for m in re.finditer(r'\{ 0x([0-9A-Fa-f]{8}), sub_', open(sys.argv[2]).read()))
disps = {int(d) for d in sys.argv[3:]}
base = 0x82000000
n = len(img) // 4
words = struct.unpack('>%dI' % n, img[:n * 4])
for i, w in enumerate(words):
    op = w >> 26
    if op not in (36, 32):  # stw, lwz
        continue
    d = w & 0xFFFF
    if d not in disps:
        continue
    addr = base + i * 4
    k = bisect.bisect_right(starts, addr) - 1
    fn = starts[k] if k >= 0 else 0
    print('%08X %s r%d,%d(r%d)  in sub_%08X' % (addr, 'stw' if op == 36 else 'lwz', (w >> 21) & 31, d,
                                                  (w >> 16) & 31, fn))
