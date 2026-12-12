import os, sys, lz4.block
B = 262144
for p in sys.argv[1:]:
    size = os.path.getsize(p); n = 64; raw = packed = 0
    with open(p, 'rb') as f:
        for i in range(n):
            f.seek((size - B) * i // (n - 1)); d = f.read(B)
            c = lz4.block.compress(d, mode='high_compression', compression=9, store_size=False)
            raw += len(d); packed += min(len(c), len(d))
    print('%-55s %6.0f MB  sample ratio %.3f' % (os.path.basename(p), size / 1048576, packed / raw))
