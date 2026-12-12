import struct, sys
# usage: imm_scan.py image.bin imm_hex [lo hi]
img = open(sys.argv[1], 'rb').read()
imm = int(sys.argv[2], 16)
lo = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x82000000
hi = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x84000000
BASE = 0x82000000
for off in range(max(0, lo - BASE), min(len(img), hi - BASE) - 3, 4):
    w = struct.unpack_from('>I', img, off)[0]
    op = w >> 26
    if op in (14, 15, 24, 25, 10, 11) and (w & 0xFFFF) == imm:
        name = {14: 'addi', 15: 'addis', 24: 'ori', 25: 'oris', 10: 'cmpli', 11: 'cmpi'}[op]
        print(f'{BASE + off:08X} {w:08X} {name}')
