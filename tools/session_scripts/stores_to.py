"""Find stores (stw/stwu/std) to an absolute guest address built with lis+disp.
usage: python -I stores_to.py image.bin 0x83EF2F78 [--loads]"""
import struct, sys

img = open(sys.argv[1], 'rb').read()
target = int(sys.argv[2], 16)
want_loads = '--loads' in sys.argv
base = 0x82000000
hi = (target + 0x8000) >> 16 & 0xFFFF
lo = target & 0xFFFF
n = len(img) // 4
words = struct.unpack('>%dI' % n, img[:n * 4])
STORE = {36: 'stw', 37: 'stwu', 38: 'stb', 44: 'sth', 62: 'std', 52: 'stfs', 54: 'stfd'}
LOAD = {32: 'lwz', 34: 'lbz', 40: 'lhz', 58: 'ld', 48: 'lfs', 50: 'lfd'}
ops = dict(STORE)
if want_loads:
    ops.update(LOAD)
for i, w in enumerate(words):
    op = w >> 26
    if op not in ops:
        continue
    d = w & 0xFFFF
    if op in (58, 62):
        d &= 0xFFFC
    if d != lo:
        continue
    ra = (w >> 16) & 31
    # look back up to 12 instructions for lis ra,hi
    for j in range(i - 1, max(0, i - 40), -1):
        p = words[j]
        if p >> 26 == 15 and (p >> 16) & 31 == 0 and (p >> 21) & 31 == ra:
            if p & 0xFFFF == hi:
                print('%08X %s r%d' % (base + i * 4, ops[op], (w >> 21) & 31))
            break
