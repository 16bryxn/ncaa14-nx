"""List ldarx / stdcx. sites in a flat PPC image (base 0x82000000), optionally in an address range."""
import struct, sys
img = open(sys.argv[1], 'rb').read()
base = 0x82000000
lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else base
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else base + len(img)
for off in range(max(0, lo - base) & ~3, min(len(img), hi - base), 4):
    w = struct.unpack_from('>I', img, off)[0]
    if (w >> 26) != 31:
        continue
    xo = (w >> 1) & 0x3FF
    if xo == 84:  # ldarx
        print(f'{base+off:08X} ldarx r{(w>>21)&31},r{(w>>16)&31},r{(w>>11)&31}')
    elif xo == 214 and (w & 1):  # stdcx.
        print(f'{base+off:08X} stdcx. r{(w>>21)&31},r{(w>>16)&31},r{(w>>11)&31}')
