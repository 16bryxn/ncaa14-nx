#!/usr/bin/env python3
"""ncaa14-nx (2026-12-11, the release's shader step): the player's deko3d_glsl.bin, made on their PC from their own
game files. The release NRO holds no game shader and no shader table (BANJO_RENUT_RELEASE_SHADERS): everything the
renderer knows about the game's shaders comes from this file, beside the NRO (banjo_renut_deko3d.cpp OpenInstalled,
package version 2). The console then compiles each shader's default variant behind the "Preparing shaders" screen at
its first start, and the rest of the variants as they are first drawn.

    python ncaa14_switch_shaders.py --game <the extracted disc's folder> [--out <folder>] [--keep-work]

The steps are the build's own (tools/switch_shaders.ps1), on the player's files:
  1. the shader containers of qkl_boot.AST and qkl_misc.AST (tools/ncaa14_shader_scan.py: every zlib stream inflated
     and scanned, to 4 levels; 601 distinct containers on the disc 0.0.0.2), named <vs|ps>_<XXH3_64>.bin;
  2. Renut's XenosRecomp: the pixel shaders' HLSL, then tools/renut_early_alpha.py and tools/pgr3_no_fallthrough.py
     over it, then the translation with DXC (the deko3d SPIR-V, and the shader table: shader_cache_deko3d.cpp);
  3. tools/deko3d_shaders.py --no-uam (SPIRV-Cross to the GLSL uam reads), tools/deko3d_glsl_opt.py (every pass);
  4. tools/deko3d_shader_package.py (the version 1 package: each shader's GLSL in a zstd frame with a dictionary);
  5. the version 2 package: the same, with the table's numbers for each shader and the build's tag (kInstalledTag).
Writes <out>/deko3d_glsl.bin (default: an "SD_CARD" folder next to this script, laid out as the card:
SD_CARD/switch/ncaa14-nx/deko3d_glsl.bin). The file is made from the game: it is the player's, never to be shared.

Where the programs are: a "bin" folder next to this script's folder (the release's shader tool: XenosRecomp.exe,
dxcompiler.dll, dxil.dll, spirv-cross.exe, zstd.exe, shader_common.h), else the repository's build trees.
Needs Python 3.8+ and nothing else installed (no pip module: tools/xxh3_py.py names the containers).
"""
import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INSTALLED_TAG = b'renut7-bnxglsl1\0'  # banjo_renut_deko3d.cpp kInstalledTag (16 bytes)
EXPECTED = 601  # NCAA Football 14's disc (0.0.0.2): distinct containers in qkl_boot.AST and qkl_misc.AST
ARCHIVES = ('qkl_boot.AST', 'qkl_misc.AST')
XEX_SIZE, XEX_SHA1 = 31870976, 'f2d268ae652c92bb5650a7d9c2d227f325a409c7'


def programs():
    b = os.path.join(ROOT, 'bin')
    if os.path.isfile(os.path.join(b, 'XenosRecomp.exe')):
        return {'xenos': os.path.join(b, 'XenosRecomp.exe'), 'spirv_cross': os.path.join(b, 'spirv-cross.exe'),
                'zstd': os.path.join(b, 'zstd.exe'), 'common': os.path.join(b, 'shader_common.h')}
    return {'xenos': os.path.join(ROOT, 'app', 'out', 'pc', 'xenos_recomp', 'build', 'XenosRecomp', 'XenosRecomp.exe'),
            'spirv_cross': os.path.join(ROOT, 'out', 'deko3d_tools', 'spirv-cross-build', 'spirv-cross.exe'),
            'zstd': r'C:\devkitPro\msys2\usr\bin\zstd.exe',
            'common': os.path.join(ROOT, 'app', 'thirdparty', 'reblue-XenosRecomp', 'XenosRecomp', 'shader_common.h')}


def say(msg):
    print(time.strftime('%H:%M:%S ') + msg, flush=True)


def find_ci(folder, name):
    for f in os.listdir(folder):
        if f.lower() == name.lower():
            return os.path.join(folder, f)
    return None


def run(cmd, env=None, what=''):
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, errors='replace')
    if r.returncode != 0:
        tail = '\n'.join((r.stdout + '\n' + r.stderr).strip().split('\n')[-20:])
        sys.exit('\nFAILED: %s (exit %d)\n%s' % (what or os.path.basename(cmd[0]), r.returncode, tail))
    return r.stdout


def py(script, *args, env=None):
    return run([sys.executable, os.path.join(HERE, script), *args], env=env, what=script)


def check_game(game):
    import hashlib
    xex = find_ci(game, 'default.xex')
    if not xex:
        sys.exit('no default.xex in %s: give the folder of the extracted disc (--game)' % game)
    if os.path.getsize(xex) != XEX_SIZE or hashlib.sha1(open(xex, 'rb').read()).hexdigest() != XEX_SHA1:
        say('WARNING: this default.xex is not the disc\'s version 0.0.0.2 (the port refuses it at start); the shaders '
            'are made anyway')
    paths = []
    for a in ARCHIVES:
        p = find_ci(game, a)
        if not p:
            sys.exit('no %s in %s: the extracted disc has it' % (a, game))
        paths.append(p)
    return paths


def scan(archives, out):
    import mmap
    sys.path.insert(0, HERE)
    import ncaa14_shader_scan as s
    seen, st = set(), s.Stats()
    for p in archives:
        with open(p, 'rb') as f:
            m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
            try:
                s.scan(m, 4, out, seen, st)
            finally:
                m.close()
    return len(seen)


def numbers(line):
    return [int(v, 0) for v in re.findall(r'0x[0-9A-Fa-f]+|\d+', line)]


def table(cpp):
    """XenosRecomp's shader table: {hash: (24 numbers of InstalledInfo less the offsets, inputs, literals)}."""
    text = open(cpp, encoding='utf-8', errors='replace').read()

    def block(name):
        m = re.search(name + r'\[\]\s*=\s*\{\n(.*?)\n\};', text, re.S)
        if not m:
            sys.exit('the shader table of %s has no %s' % (cpp, name))
        return [numbers(line) for line in m.group(1).split('\n') if line.strip()]
    entries = block('ShaderCacheEntry g_shaderCacheEntries')
    inputs = block('ShaderVertexInput g_shaderVertexInputs')
    literals = block('ShaderLiteral g_shaderLiterals')
    layout = re.search(r'g_shaderCacheLayout\s*=\s*(\d+)', text)
    if not layout or layout.group(1) != '7' or any(len(e) != 29 for e in entries) or \
            any(len(i) != 7 for i in inputs) or any(len(l) != 5 for l in literals):
        sys.exit('the shader table is not the layout this tool writes (shader_cache.h, layout 7)')
    out = {}
    for e in entries:
        vi_off, vi_n, lit_off, lit_n = e[24:28]
        out[e[0]] = (e[5:24], e[28], inputs[vi_off:vi_off + vi_n], literals[lit_off:lit_off + lit_n])
    return out


def version2(v1_path, tab, out_path):
    """The version 1 package with the table's numbers after it, as banjo_renut_deko3d.cpp OpenInstalled reads them."""
    v1 = open(v1_path, 'rb').read()
    magic, version, count, dict_size, table_offset, data_offset = struct.unpack_from('<4s5I', v1, 0)
    if magic != b'BDKG' or version != 1:
        sys.exit('deko3d_shader_package.py did not write a version 1 package')
    hashes = [struct.unpack_from('<Q', v1, table_offset + 56 * i)[0] for i in range(count)]
    missing = [h for h in hashes if h not in tab]
    if missing:
        sys.exit('%d packaged shaders are not in the shader table, e.g. %016X' % (len(missing), missing[0]))
    info, all_inputs, all_literals = bytearray(), [], []
    for h in hashes:
        nums, flags, inputs, literals = tab[h]
        # spec, vertex fetch memory, texture fetch, memexport x8, float constants x8 | offsets and counts | flags
        info += struct.pack('<19I', *nums)
        info += struct.pack('<4I', len(all_inputs), len(inputs), len(all_literals), len(literals))
        info += struct.pack('<I', flags)
        all_inputs += inputs
        all_literals += literals
    body = bytearray(INSTALLED_TAG)
    body += struct.pack('<2I', len(all_inputs), len(all_literals))
    body += info
    for usage, index, fetch, fmt, flags, stride, offset in all_inputs:
        body += struct.pack('<6BH', usage, index, fetch, fmt, flags, stride, offset)
    for reg, a, b, c, d in all_literals:
        body += struct.pack('<5I', reg, a, b, c, d)
    pad = -len(v1) % 8
    info_offset = len(v1) + pad
    header = struct.pack('<4s7I', b'BDKG', 2, count, dict_size, table_offset, data_offset, info_offset, len(body))
    with open(out_path, 'wb') as f:
        f.write(header + v1[32:] + b'\0' * pad + bytes(body))
    return count, len(all_inputs), len(all_literals)


def main():
    ap = argparse.ArgumentParser(description='Makes deko3d_glsl.bin for ncaa14-nx from your own game files.')
    ap.add_argument('--game', required=True, help='the folder of the extracted disc (default.xex, qkl_*.AST, data)')
    ap.add_argument('--out', default=os.path.join(ROOT if os.path.isdir(os.path.join(ROOT, 'bin')) else os.getcwd(),
                                                  'SD_CARD', 'switch', 'ncaa14-nx'))
    ap.add_argument('--work', default='', help='the working folder (default: _ncaa14_shader_work in --out)')
    ap.add_argument('--keep-work', action='store_true')
    a = ap.parse_args()
    prog = programs()
    for k, p in prog.items():
        if not os.path.isfile(p):
            sys.exit('missing: %s (%s)' % (p, k))
    game = os.path.abspath(a.game)
    out = os.path.abspath(a.out)
    # The working folder: one of this tool's own (a marker file in it), never a folder that was there before.
    work = os.path.abspath(a.work or os.path.join(out, '_ncaa14_shader_work'))
    marker = os.path.join(work, '.ncaa14_shader_work')
    archives = check_game(game)
    if os.path.exists(work):
        if not os.path.isfile(marker):
            sys.exit('%s exists and is not this tool\'s working folder: give another --work' % work)
        shutil.rmtree(work)
    for d in ('containers', 'early_alpha_hlsl', 'spirv', 'pkg'):
        os.makedirs(os.path.join(work, d))
    open(marker, 'w').close()
    os.makedirs(out, exist_ok=True)
    start = time.time()

    say('1/5 finding the shaders in %s' % ', '.join(os.path.basename(p) for p in archives))
    found = scan(archives, os.path.join(work, 'containers'))
    say('    %d shader containers%s' % (found, '' if found == EXPECTED else
                                       ' (the disc 0.0.0.2 has %d: is this the right game?)' % EXPECTED))
    if not found:
        sys.exit('no shaders found')

    env = dict(os.environ)
    env.pop('BANJO_CENTROID', None)
    say('2/5 translating them (XenosRecomp and DXC; a few minutes)')
    containers = os.path.join(work, 'containers')
    early = os.path.join(work, 'early_alpha_hlsl')
    run([prog['xenos'], containers, os.path.join(work, 'early_alpha_pass1.cpp'), prog['common'], early],
        env=dict(env, BANJO_HLSL_DUMP_ONLY='1'), what='XenosRecomp (the HLSL dump)')
    py('renut_early_alpha.py', early)
    py('pgr3_no_fallthrough.py', early, '--hash-file', os.path.join(HERE, 'pgr3_no_fallthrough_hashes.txt'))
    spirv = os.path.join(work, 'spirv')
    run([prog['xenos'], containers, os.path.join(work, 'shader_cache_deko3d.cpp'), prog['common']],
        env=dict(env, BANJO_HLSL_OVERRIDE=early, BANJO_DEKO3D_SPIRV_DIR=spirv), what='XenosRecomp (the translation)')
    fails = [f for f in os.listdir(spirv) if f.endswith('.fail')]
    spvs = [f for f in os.listdir(spirv) if f.endswith('.spv')]
    if fails or len(spvs) != found:
        sys.exit('%d of %d shaders did not compile (%s)' % (found - len(spvs), found, ', '.join(fails[:5])))

    say('3/5 converting them for the Switch (SPIRV-Cross and the GLSL passes)')
    py('deko3d_shaders.py', '--spirv', spirv, '--out', work, '--no-uam', env=dict(env, NCAA14_SPIRV_CROSS=prog['spirv_cross']))
    glsl = [f for f in os.listdir(os.path.join(work, 'glsl')) if f.endswith('.glsl')]
    if len(glsl) != found:
        sys.exit('%d of %d shaders did not convert (see %s)' % (found - len(glsl), found, os.path.join(work, 'report.txt')))
    py('deko3d_glsl_opt.py', '--in', os.path.join(work, 'glsl'), '--out', os.path.join(work, 'glsl_opt'))

    say('4/5 packing them')
    cwd = os.getcwd()
    os.chdir(work)  # the packer passes zstd paths relative to the working folder
    try:
        py('deko3d_shader_package.py', '--glsl', os.path.join(work, 'glsl_opt'), '--out', os.path.join(work, 'pkg'),
           env=dict(env, NCAA14_ZSTD=prog['zstd']))
    finally:
        os.chdir(cwd)

    say('5/5 adding the shader table')
    target = os.path.join(out, 'deko3d_glsl.bin')
    n, inputs, literals = version2(os.path.join(work, 'pkg', 'deko3d_glsl.bin'),
                                   table(os.path.join(work, 'shader_cache_deko3d.cpp')), target)
    if not a.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    say('done in %.0f s: %d shaders (%d vertex inputs, %d literals), %.1f MB' %
        (time.time() - start, n, inputs, literals, os.path.getsize(target) / 1048576))
    print('\nCopy %s\nto sdmc:/switch/ncaa14-nx/deko3d_glsl.bin on your SD card (beside ncaa14-nx.nro).\n'
          'It is made from your game: keep it to yourself.' % target)


if __name__ == '__main__':
    main()
