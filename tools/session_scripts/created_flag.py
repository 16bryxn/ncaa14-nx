"""Functions that OR 0x00100000 (D3D 'created' flag) into a word and store it at offset 0: the XDK's Create*.
usage: python -I created_flag.py image.bin init.cpp"""
import bisect, re, struct, sys

img = open(sys.argv[1], 'rb').read()
starts = sorted(int(m.group(1), 16) for m in re.finditer(r'\{ 0x([0-9A-Fa-f]{8}), sub_', open(sys.argv[2]).read()))
base = 0x82000000
n = len(img) // 4
w = struct.unpack('>%dI' % n, img[:n * 4])
for i in range(n - 3):
    x = w[i]
    if x >> 26 == 25 and x & 0xFFFF == 0x10:  # oris rA,rS,0x10
        ra = (x >> 16) & 31
        for j in range(i + 1, i + 4):
            y = w[j]
            if y >> 26 == 36 and (y >> 21) & 31 == ra and y & 0xFFFF == 0:  # stw ra,0(rB)
                addr = base + i * 4
                fn = starts[bisect.bisect_right(starts, addr) - 1]
                print('%08X in sub_%08X' % (addr, fn))
                break
