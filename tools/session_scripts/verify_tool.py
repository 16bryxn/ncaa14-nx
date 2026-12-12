"""Checks the shader tool's output against the build's: argv[1] = the tool's work folder, argv[2] = its deko3d_glsl.bin.
1. every GLSL file of work/glsl_opt equals out/deko3d_shaders/glsl_opt's (the build's), and the same set;
2. the v2 package read back (as banjo_renut_deko3d.cpp OpenInstalled reads it) equals the NRO's own table
   (app/out/renut_switch/shader_cache_switch.cpp) for every shader;
3. each packaged shader decompresses (zstd with the dictionary) to the GLSL file of the same hash."""
import os
import struct
import sys

sys.path.insert(0, 'D:/ncaa14/ncaa14-nx/tools')
import ncaa14_switch_shaders as t  # noqa: E402

work, pkg = sys.argv[1], sys.argv[2]
ref_dir = 'D:/ncaa14/ncaa14-nx/out/deko3d_shaders/glsl_opt'
mine_dir = os.path.join(work, 'glsl_opt')
ref = {f for f in os.listdir(ref_dir) if f.endswith('.glsl')}
mine = {f for f in os.listdir(mine_dir) if f.endswith('.glsl')}
print('glsl: build %d, tool %d, only build %d, only tool %d' % (len(ref), len(mine), len(ref - mine), len(mine - ref)))
diff = [f for f in sorted(ref & mine) if open(os.path.join(ref_dir, f), 'rb').read() != open(os.path.join(mine_dir, f), 'rb').read()]
print('glsl files that differ: %d %s' % (len(diff), diff[:5]))

nro = t.table('D:/ncaa14/ncaa14-nx/app/out/renut_switch/shader_cache_switch.cpp')
tool_tab = t.table(os.path.join(work, 'shader_cache_deko3d.cpp'))
print('tables: NRO %d entries, tool %d; tool entries not equal to the NRO\'s: %d' %
      (len(nro), len(tool_tab), sum(1 for h, v in tool_tab.items() if nro.get(h) != v)))

data = open(pkg, 'rb').read()
magic, version, count, dict_size, table_offset, data_offset, info_offset, info_size = struct.unpack_from('<4s7I', data, 0)
assert magic == b'BDKG' and version == 2, (magic, version)
tag = data[info_offset:info_offset + 16]
n_in, n_lit = struct.unpack_from('<2I', data, info_offset + 16)
assert tag == t.INSTALLED_TAG and info_size == 24 + 96 * count + 8 * n_in + 20 * n_lit
base = info_offset + 24
inputs_at, lits_at = base + 96 * count, base + 96 * count + 8 * n_in
bad = 0
entries = []
for i in range(count):
    h, = struct.unpack_from('<Q', data, table_offset + 56 * i)
    entries.append(h)
    v = struct.unpack_from('<24I', data, base + 96 * i)
    nums, (vi_off, vi_n, lit_off, lit_n), flags = list(v[:19]), v[19:23], v[23]
    ins = [list(struct.unpack_from('<6BH', data, inputs_at + 8 * k)) for k in range(vi_off, vi_off + vi_n)]
    lits = [list(struct.unpack_from('<5I', data, lits_at + 20 * k)) for k in range(lit_off, lit_off + lit_n)]
    want = nro.get(h)
    if want is None or (want[0], want[1], want[2], want[3]) != (nums, flags, ins, lits):
        bad += 1
print('v2 package: %d shaders, %d inputs, %d literals; entries not equal to the NRO table: %d; sorted: %s' %
      (count, n_in, n_lit, bad, entries == sorted(entries)))
print('NRO table shaders missing from the package: %d' % len(set(nro) - set(entries)))

# 3. decompress each entry and compare with the GLSL of its hash
try:
    from compression import zstd
except ImportError:
    zstd = None
if zstd:
    d = zstd.ZstdDict(data[32:32 + dict_size]) if dict_size else None
    by_hash = {}
    for f in mine:
        by_hash[int(f[3:19], 16)] = f
    mism = 0
    for i, h in enumerate(entries):
        _, off, csize, size = struct.unpack_from('<QIII', data, table_offset + 56 * i)
        blob = data[data_offset + off:data_offset + off + csize]
        out = zstd.decompress(blob, zstd_dict=d) if d else zstd.decompress(blob)
        src = open(os.path.join(mine_dir, by_hash[h]), 'rb').read()
        if out != src:
            mism += 1
    print('decompressed shaders not equal to their GLSL: %d of %d' % (mism, count))
else:
    print('no compression.zstd: decompression not checked')
