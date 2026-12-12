#!/usr/bin/env python3
"""ncaa14-nx (2026-12-11): XXH3_64bits (seed 0, the default secret) in plain Python, for the player's shader tool
(tools/ncaa14_switch_shaders.py), which must run on a stock Python without the xxhash module. The names Renut keys
shaders by are <vs|ps>_<XXH3_64 of the container>; this gives the same number as xxhash's xxh3_64_intdigest
(checked on NCAA's 601 containers: tools/xxh3_py.py --check <folder of vs_/ps_ .bin files>).

From xxHash's xxhash.h (BSD-2-Clause, Yann Collet): XXH3_len_0to16_64b, XXH3_len_17to128_64b, XXH3_len_129to240_64b
and XXH3_hashLong_64b with the scalar accumulate and scramble.
"""
import struct
import sys

M64 = (1 << 64) - 1
P32_1, P32_2, P32_3 = 0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D
P64_1, P64_2, P64_3 = 0x9E3779B185EBCA87, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9
P64_4, P64_5 = 0x85EBCA77C2B2AE63, 0x27D4EB2F165667C5
PMX1, PMX2 = 0x165667919E3779F9, 0x9FB21C651E98DF25
SECRET = bytes.fromhex(
    'b8fe6c3923a44bbe7c01812cf721ad1cded46de9839097db7240a4a4b7b3671f'
    'cb79e64eccc0e578825ad07dccff7221b8084674f743248ee03590e6813a264c'
    '3c2852bb91c300cb88d0658b1b532ea371644897a20df94e3819ef46a9deacd8'
    'a8fa763fe39c343ff9dcbbc7c70b4f1d8a51e04bcdb45931c89f7ec9d9787364'
    'eac5ac8334d3ebc3c581a0fffa1363eb170ddd51b7f0da49d316552629d4689e'
    '2b16be587d47a1fc8ff8b8d17ad031ce45cb3a8f95160428afd7fbcabb4b407e')
assert len(SECRET) == 192


def _r64(b, o):
    return struct.unpack_from('<Q', b, o)[0]


def _r32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def _fold(a, b):
    p = (a & M64) * (b & M64)
    return (p & M64) ^ (p >> 64)


def _avalanche(h):
    h ^= h >> 37
    h = (h * PMX1) & M64
    return h ^ (h >> 32)


def _xxh64_avalanche(h):
    h ^= h >> 33
    h = (h * P64_2) & M64
    h ^= h >> 29
    h = (h * P64_3) & M64
    return h ^ (h >> 32)


def _rotl(x, r):
    return ((x << r) | (x >> (64 - r))) & M64


def _rrmxmx(h, n):
    h ^= _rotl(h, 49) ^ _rotl(h, 24)
    h = (h * PMX2) & M64
    h ^= ((h >> 35) + n) & M64
    h = (h * PMX2) & M64
    return h ^ (h >> 28)


def _mix16(d, o, s):
    return _fold(_r64(d, o) ^ _r64(SECRET, s), _r64(d, o + 8) ^ _r64(SECRET, s + 8))


def xxh3_64(data):
    d = bytes(data)
    n = len(d)
    if n <= 16:
        if n > 8:
            lo = _r64(d, 0) ^ (_r64(SECRET, 24) ^ _r64(SECRET, 32))
            hi = _r64(d, n - 8) ^ (_r64(SECRET, 40) ^ _r64(SECRET, 48))
            swapped = struct.unpack('<Q', struct.pack('>Q', lo))[0]
            return _avalanche((n + swapped + hi + _fold(lo, hi)) & M64)
        if n >= 4:
            v = (_r32(d, n - 4) + (_r32(d, 0) << 32)) & M64
            return _rrmxmx(v ^ (_r64(SECRET, 8) ^ _r64(SECRET, 16)), n)
        if n > 0:
            combined = (d[0] << 16) | (d[n >> 1] << 24) | d[n - 1] | (n << 8)
            return _xxh64_avalanche(combined ^ (_r32(SECRET, 0) ^ _r32(SECRET, 4)))
        return _xxh64_avalanche(_r64(SECRET, 56) ^ _r64(SECRET, 64))
    if n <= 128:
        acc = (n * P64_1) & M64
        if n > 32:
            if n > 64:
                if n > 96:
                    acc += _mix16(d, 48, 96) + _mix16(d, n - 64, 112)
                acc += _mix16(d, 32, 64) + _mix16(d, n - 48, 80)
            acc += _mix16(d, 16, 32) + _mix16(d, n - 32, 48)
        acc += _mix16(d, 0, 0) + _mix16(d, n - 16, 16)
        return _avalanche(acc & M64)
    if n <= 240:
        acc = (n * P64_1) & M64
        for i in range(8):
            acc += _mix16(d, 16 * i, 16 * i)
        acc = _avalanche(acc & M64)
        for i in range(8, n // 16):
            acc += _mix16(d, 16 * i, 16 * (i - 8) + 3)
        acc += _mix16(d, n - 16, 136 - 17)
        return _avalanche(acc & M64)
    # the long path: 64-byte stripes, 16 a block, a scramble after each block
    acc = [P32_3, P64_1, P64_2, P64_3, P64_4, P32_2, P64_5, P32_1]
    sec = [_r64(SECRET, 8 * i) for i in range(24)]

    def stripe(o, s8):  # s8: the secret's offset in 8-byte words... any byte offset, read directly
        for i in range(8):
            v = _r64(d, o + 8 * i)
            k = v ^ _r64(SECRET, s8 + 8 * i)
            acc[i ^ 1] = (acc[i ^ 1] + v) & M64
            acc[i] = (acc[i] + (k & 0xFFFFFFFF) * (k >> 32)) & M64

    per_block, block = 16, 1024
    blocks = (n - 1) // block
    for b in range(blocks):
        for s in range(per_block):
            stripe(b * block + 64 * s, 8 * s)
        for i in range(8):  # scramble with the secret's last 64 bytes
            a = acc[i]
            a ^= a >> 47
            a ^= sec[16 + i]
            acc[i] = (a * P32_1) & M64
    for s in range(((n - 1) - block * blocks) // 64):
        stripe(blocks * block + 64 * s, 8 * s)
    stripe(n - 64, 192 - 64 - 7)
    result = (n * P64_1) & M64
    for i in range(4):
        result += _fold(acc[2 * i] ^ _r64(SECRET, 11 + 16 * i), acc[2 * i + 1] ^ _r64(SECRET, 11 + 16 * i + 8))
    return _avalanche(result & M64)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--check':
        import os
        import re
        bad = good = 0
        for f in sorted(os.listdir(sys.argv[2])):
            m = re.fullmatch(r'(vs|ps)_([0-9a-fA-F]{16})\.bin', f)
            if not m:
                continue
            h = xxh3_64(open(os.path.join(sys.argv[2], f), 'rb').read())
            if h == int(m.group(2), 16):
                good += 1
            else:
                bad += 1
                print('differs: %s -> %016x' % (f, h))
        print('%d agree, %d differ' % (good, bad))
        return 1 if bad or not good else 0
    for p in sys.argv[1:]:
        print('%016x  %s' % (xxh3_64(open(p, 'rb').read()), p))
    return 0


if __name__ == '__main__':
    sys.exit(main())
