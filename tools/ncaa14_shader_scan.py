#!/usr/bin/env python3
"""ncaa14-nx (2026-12-07, step 3's census): every shader container (0x102A11xx, renut_shader_dump.py's header checks) in
NCAA Football 14's data files and executable image, written as <out>/{vs,ps}_<xxh3_64>.bin, the names Renut's renderer
looks shaders up by.

The game's archives (BGFA1.05, qkl_*.AST) hold their entries as whole zlib streams (EA's zlib 1.2.5.f-ea in the image),
and an entry is often a BGFA archive again: each file is scanned as it is, then every zlib stream in it (a 0x78 header
that inflates to its end) is inflated and scanned the same way, to --depth levels. Unaligned scan (a container may sit at
any byte of an entry). Files are memory-mapped, read only; nothing is written but the containers. Entries in another
compression (the image also names refpack "chunkref" and "lzx") are not seen: the per-file "other" count is the bytes no
zlib stream covered in files that look compressed.

Uses the xxhash module when it is installed, else tools/xxh3_py.py (the same names).
  python tools/ncaa14_shader_scan.py --game D:/ncaa14/game --image out/renut_image.bin --out out/renut_shader_dump
"""
import argparse
import mmap
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from renut_shader_dump import find_shader_headers  # noqa: E402
try:
    import xxhash
except ImportError:  # ncaa14-nx (2026-12-11): the player's shader tool runs on a stock Python (tools/xxh3_py.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import xxh3_py

    class xxhash:  # noqa: N801 (the module's name, as the code below uses it)
        @staticmethod
        def xxh3_64_hexdigest(b):
            return '%016x' % xxh3_py.xxh3_64(b)

ZHDR = re.compile(rb'\x78[\x01\x5e\x9c\xda]')
STEP = 1 << 20
MAX_OUT = 512 << 20


class Stats:
    def __init__(self):
        self.vs = self.ps = self.new = self.streams = self.inflated = 0


def dump(data, out, seen, st):
    for h in find_shader_headers(data, aligned=False):
        virt, phys = struct.unpack_from('>II', data, h + 4)
        if h + virt + phys > len(data):
            continue
        blob = bytes(data[h:h + virt + phys])
        kind = 'vs' if struct.unpack_from('>I', data, h)[0] & 1 else 'ps'
        name = '%s_%s.bin' % (kind, xxhash.xxh3_64_hexdigest(blob))
        if kind == 'vs':
            st.vs += 1
        else:
            st.ps += 1
        if name not in seen:
            seen.add(name)
            st.new += 1
            path = os.path.join(out, name)
            if not os.path.exists(path):
                with open(path, 'wb') as f:
                    f.write(blob)


def inflate_at(data, o):
    """The stream at o: (output, end offset) if it inflates to its end, else None."""
    z = zlib.decompressobj()
    parts = []
    size = 0
    at = o
    n = len(data)
    try:
        while at < n:
            chunk = data[at:at + STEP]
            parts.append(z.decompress(chunk))
            size += len(parts[-1])
            if z.eof:
                return b''.join(parts), at + len(chunk) - len(z.unused_data)
            if size > MAX_OUT:
                return None
            at += len(chunk)
    except zlib.error:
        return None
    return None


def scan(data, depth, out, seen, st):
    dump(data, out, seen, st)
    if depth <= 0:
        return 0
    covered = 0
    skip = 0
    for m in ZHDR.finditer(data):
        o = m.start()
        if o < skip:
            continue
        r = inflate_at(data, o)
        if not r:
            continue
        body, end = r
        if len(body) < 64:
            continue
        st.streams += 1
        st.inflated += len(body)
        covered += end - o
        skip = end
        scan(body, depth - 1, out, seen, st)
    return covered


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--image')
    ap.add_argument('--out', required=True)
    ap.add_argument('--depth', type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    seen = set(n for n in os.listdir(a.out) if n.endswith('.bin'))
    sources = [a.image] if a.image else []
    for d, _, names in os.walk(a.game):
        for n in sorted(names):
            sources.append(os.path.join(d, n))
    tot = Stats()
    rows = []
    for path in sources:
        size = os.path.getsize(path)
        if size < 0x24:
            continue
        st = Stats()
        with open(path, 'rb') as f:
            m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
            try:
                covered = scan(m, a.depth, a.out, seen, st)
            finally:
                m.close()
        for k in ('vs', 'ps', 'new', 'streams', 'inflated'):
            setattr(tot, k, getattr(tot, k) + getattr(st, k))
        name = '(image)' if path == a.image else os.path.relpath(path, a.game)
        rows.append((name, size, st, covered))
        print(f'{name}: {st.vs} vs, {st.ps} ps, {st.new} new; {st.streams} zlib streams covering {covered / size:.0%}, '
              f'{st.inflated / 2**20:.0f} MiB inflated', flush=True)
    print('---')
    for name, size, st, covered in rows:
        if st.vs or st.ps or st.streams:
            print(f'{name:60s} {size / 2**20:9.1f} MiB  vs {st.vs:6d}  ps {st.ps:6d}  new {st.new:6d}  '
                  f'zlib {covered / size:4.0%}')
    print(f'total: {tot.vs} vertex, {tot.ps} pixel containers found; {tot.new} distinct new; {len(seen)} in {a.out}; '
          f'{tot.streams} zlib streams, {tot.inflated / 2**30:.1f} GiB inflated')


if __name__ == '__main__':
    sys.exit(main())
