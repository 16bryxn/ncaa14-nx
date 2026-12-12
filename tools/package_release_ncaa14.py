#!/usr/bin/env python3
"""ncaa14-nx (2026-12-11): the release package, with the checks a release must pass before anything is published.

    python tools/package_release_ncaa14.py --version 1.0.0 [--build app/out/switch-release] [--out out/release]
        [--toml dist/switch/ncaa14-nx/ncaa14.toml] [--allow-embedded-shaders]

Writes out/release/ncaa14-nx-<version>/:
    COPY_TO_SD/switch/ncaa14-nx/ncaa14-nx.nro   the NRO (renut.nro of the build folder)
    COPY_TO_SD/switch/ncaa14-nx/ncaa14.toml     the player's settings (--toml)
    README.txt, INSTALL.txt                     docs/release/
    LICENSE, THIRD_PARTY_NOTICES.md             the repository's
    shader_tool/                                the PC tool the player runs on their own game folder to make
                                                deko3d_glsl.bin (Make shaders.bat, tools/, bin/ with XenosRecomp,
                                                SPIRV-Cross and zstd, licenses/)
    source_<commit>.tgz                         git archive of HEAD (no game data, no generated code: the repo has none)
    ncaa14-nx-<version>-debug.elf               the unstripped ELF (crash addresses map to it), beside the package
    SHA256SUMS.txt
and checks, failing the package on any:
    - the working tree is clean (the source archive is the build's commit) and the NRO is newer than HEAD's commit;
    - the build folder's CMakeCache: in-place copies on, no guard forms, PGO use, LTO on; and no game shader built into
      the NRO (BANJO_RENUT_RELEASE_SHADERS=ON, the empty table of renut_release_shaders.py --empty-table, no GLSL
      package) unless --allow-embedded-shaders;
    - the shader tool complete, its programs' licences included;
    - no file of the game (by name and extension) in the package or the source archive, and only the expected files;
    - no personal detail in any text file, the source archive's files or the NRO's strings: home folders
      (C:\\Users\\..., /home/...), e-mail addresses other than GitHub noreply ones, home-network addresses
      (192.168.x.x, 10.x.x.x, 172.16-31.x.x).
Game data and keys never go into a release; this script only reads the build folder and the repository.
"""
import argparse
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_NAMES = re.compile(r'(?i)(\.xex$|\.xexp$|\.ast$|\.sbs$|\.big$|\.iso$|\.xiso$|\.lz4b$|\.dat$|deko3d_glsl\.bin$|'
                        r'deko3d_shaders\.bin|pipeline_list\.bin$|(^|/)renut_shader_dump(/|$)|shader_capture|'
                        r'deko3d_variants|(vs|ps)_[0-9a-f]{16}\.bin$|shader_cache_deko3d\.cpp$|'
                        r'deko3d_glsl_switch\.cpp$|prod\.keys|title\.keys|\.nca$|\.nsp$|\.xci$)')
# Artwork of a game that must not ship (SHA-256): the base's app/icon/app.ico, Beautiful Katamari's cover (replaced
# 2026-12-11 by tools/ncaa14_make_icon.py's).
OLD_ARTWORK = {'e0de318d95922a5e662ee8aaf36af3dc1f3663df2d27d3904d74b11965ca2c02'}
# In the package (not the source, whose sdk has the port's own GLSL): no shader in any compiled or translated form.
PACKAGE_SHADER_NAMES = re.compile(r'(?i)(\.dksh$|\.spv$|\.glsl$|\.hlsl$|_ncaa14_shader_work)')
# Nor any part of Microsoft's DirectX Shader Compiler (the shader tool downloads it on the player's PC).
PACKAGE_DXC_NAMES = re.compile(r'(?i)(dxcompiler\.dll$|dxil\.dll$|dxc\.exe$|dxv\.exe$|dxc_[0-9_]+\.zip$|'
                               r'DirectXShaderCompiler)')
# The PC shader tool (tools/ncaa14_switch_shaders.py, run by the player on their own game folder): its scripts, the
# GLSL passes' lists, and the programs, from where the port's build has them. Microsoft's DirectX Shader Compiler is not
# among them (2026-12-11, the user's choice): the tool downloads its official release on the player's PC.
SHADER_TOOL_SCRIPTS = ('ncaa14_switch_shaders.py', 'ncaa14_shader_scan.py', 'renut_shader_dump.py', 'xxh3_py.py',
                       'renut_early_alpha.py', 'early_alpha.py', 'pgr3_no_fallthrough.py',
                       'pgr3_no_fallthrough_hashes.txt', 'deko3d_shaders.py', 'deko3d_glsl.py', 'deko3d_glsl_opt.py',
                       'deko3d_shader_package.py', 'noearly_keep.txt', 'gpr32_shaders.txt', 'lightbranch_shaders.txt',
                       'nullps_shaders.txt', 'skinonce_shaders.txt', 'twinsel_shaders.txt', 'glsl_pass_exclude.txt')
SHADER_TOOL_BIN = (
    ('XenosRecomp.exe', 'app/out/pc/xenos_recomp/build/XenosRecomp/XenosRecomp.exe'),
    ('shader_common.h', 'app/thirdparty/reblue-XenosRecomp/XenosRecomp/shader_common.h'),
    ('spirv-cross.exe', 'out/deko3d_tools/spirv-cross-build/spirv-cross.exe'),
    ('zstd.exe', r'C:\devkitPro\msys2\clang64\bin\zstd.exe'),
    ('libzstd.dll', r'C:\devkitPro\msys2\clang64\bin\libzstd.dll'),
)
# The licences the shader tool's programs come under (licenses/ of the package): each must be there.
SHADER_TOOL_LICENSES = (
    ('XenosRecomp.txt', 'app/thirdparty/reblue-XenosRecomp/LICENSE.md'),
    ('zstd.txt', 'app/thirdparty/reblue-XenosRecomp/thirdparty/zstd/LICENSE'),
    ('SPIRV-Cross.txt', 'docs/release/licenses/SPIRV-Cross-LICENSE.txt'),
)
HOME = re.compile(rb'(?i)([A-Z]:[\\/]+Users[\\/]+(?!Public|Default)[A-Za-z0-9._ -]+|/home/[A-Za-z0-9._-]+|'
                  rb'/Users/[A-Za-z0-9._-]+)')
EMAIL = re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
LAN = re.compile(rb'(?<![0-9.])(192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|'
                 rb'172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![0-9.])')
EMAIL_OK = re.compile(rb'(?i)(noreply|no-reply|example\.(com|org)|@users\.noreply\.github\.com$)')
# Known public third-party strings (2026-12-12, release 0.1.0's check), each exact; anything else still fails:
# - devkitPro's prebuilt libstdc++ and newlib keep their maintainer's build path in assertion strings (every devkitA64
#   NRO carries it);
# - the Karla font's OFL copyright line (the menu font) and FFmpeg's public mailing list, in the NRO's strings.
HOME_OK_PREFIX = (b'/home/davem/projects/devkitpro/',)
EMAIL_OK_EXACT = (b'pinhorn.typedesign@gmail.com', b'ffmpeg-devel@ffmpeg.org')
TEXT_EXT = ('.txt', '.md', '.toml', '.py', '.ps1', '.bat', '.cpp', '.h', '.hpp', '.c', '.cmake', '.json', '.yml',
            '.yaml', '.ini', '.cfg', '.hlsl', '.glsl', '.inl', '.in', '.sh', '.js', '.mjs', '')


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout


def personal(data, where, problems, binary=False, emails=None):
    """emails: a dict to collect addresses in (the source's upstream copyright headers: listed for a look, not
    failed); None: an address fails the package."""
    for m in HOME.finditer(data):
        if data.startswith(HOME_OK_PREFIX, m.start()) or m.group(0).endswith(b'...'):
            continue  # a known toolchain path, or a pattern's own description ("C:\Users\...", "/home/...")
        problems.append('%s: a home folder: %r' % (where, m.group(0)[:60]))
    for m in EMAIL.finditer(data):
        if m.group(0) in EMAIL_OK_EXACT:
            continue
        if not EMAIL_OK.search(m.group(0)):
            # in an NRO, version strings like name@GLIBCXX look like addresses; only real domains count there
            if binary and not re.search(rb'\.(com|org|net|edu|io|me|de|uk|fr|jp)$', m.group(0), re.I):
                continue
            if emails is not None:
                emails[m.group(0)] = emails.get(m.group(0), 0) + 1
            else:
                problems.append('%s: an e-mail address: %r' % (where, m.group(0)[:60]))
    if not binary:
        for m in LAN.finditer(data):
            problems.append('%s: a home-network address: %r' % (where, m.group(0)))


def nro_strings(data, least=6):
    return b'\n'.join(re.findall(rb'[\x20-\x7e]{%d,}' % least, data))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', required=True)
    ap.add_argument('--build', default='app/out/switch-release')
    ap.add_argument('--out', default='out/release')
    ap.add_argument('--toml', default='dist/switch/ncaa14-nx/ncaa14.toml')
    ap.add_argument('--allow-embedded-shaders', action='store_true')
    a = ap.parse_args()
    problems = []
    build = os.path.join(ROOT, a.build)
    nro, elf = os.path.join(build, 'renut.nro'), os.path.join(build, 'renut')
    for f in (nro, os.path.join(ROOT, a.toml), os.path.join(ROOT, 'docs', 'release', 'README.txt'),
              os.path.join(ROOT, 'docs', 'release', 'INSTALL.txt')):
        if not os.path.isfile(f):
            sys.exit('missing: %s' % f)

    if git('status', '--porcelain', '--untracked-files=no').strip():
        problems.append('the working tree has uncommitted changes: commit first (the source archive is HEAD)')
    commit = git('rev-parse', '--short=8', 'HEAD').decode().strip()
    # 2026-12-12: the newest commit that touched anything the NRO is built from: commits of only the docs, the
    # README, the session scripts or this packager need no new build (they are not in the NRO).
    commit_time = int(git('log', '-1', '--format=%ct', '--', '.', ':(exclude)docs', ':(exclude)README.md',
                          ':(exclude)tools/package_release_ncaa14.py',
                          ':(exclude)tools/session_scripts').decode().strip())
    if os.path.getmtime(nro) < commit_time:
        problems.append('the NRO is older than the last commit of its sources (HEAD %s): build it from this commit'
                        % commit)

    cache = open(os.path.join(build, 'CMakeCache.txt'), encoding='utf-8', errors='replace').read()
    def cached(key):
        m = re.search(r'^%s:[A-Z]+=(.*)$' % key, cache, re.M)
        return m.group(1).strip() if m else ''
    for key, want in (('SASRT_HOT_IN_PLACE', 'ON'), ('SASRT_HOT_GUARD_FORMS', 'OFF'), ('BANJO_PGO', 'use'),
                      ('BANJO_SWITCH_LTO', 'ON')):
        if cached(key).upper() != want.upper():
            problems.append('CMakeCache %s is %r, a release needs %s' % (key, cached(key), want))
    if cached('BANJO_RENUT_RELEASE_SHADERS').upper() != 'ON' and not a.allow_embedded_shaders:
        problems.append('the NRO has the game\'s translated shaders built in (BANJO_RENUT_RELEASE_SHADERS is not ON): '
                        'game data; build the release form, or decide otherwise and pass --allow-embedded-shaders')
    if not a.allow_embedded_shaders:
        # The release table: empty (tools/renut_release_shaders.py --empty-table), and no GLSL package built in.
        table_cpp, glsl_cpp = cached('BANJO_RENUT_SHADER_CACHE_CPP'), cached('BANJO_DEKO3D_GLSL_CPP')
        table_src = open(table_cpp, encoding='utf-8', errors='replace').read() if os.path.isfile(table_cpp) else ''
        if not re.search(r'g_shaderCacheEntryCount\s*=\s*0\s*;', table_src) or 'g_compressedSpirvCache[] = {0}' not in table_src:
            problems.append('the shader table built into the NRO (%s) is not the empty one: run '
                            'tools/renut_release_shaders.py --empty-table and rebuild' % (table_cpp or '?'))
        if glsl_cpp and os.path.exists(glsl_cpp):
            problems.append('a GLSL package is built into the NRO (%s): remove it and rebuild' % glsl_cpp)
    shader_tool = []  # (the package's path, the source)
    for f in SHADER_TOOL_SCRIPTS:
        shader_tool.append(('shader_tool/tools/' + f, os.path.join(ROOT, 'tools', f)))
    for f, src in SHADER_TOOL_BIN:
        shader_tool.append(('shader_tool/bin/' + f, os.path.join(ROOT, src)))
    for f, src in SHADER_TOOL_LICENSES:
        shader_tool.append(('shader_tool/licenses/' + f, os.path.join(ROOT, src)))
    for f in ('Make shaders.bat', 'README.txt'):
        shader_tool.append(('shader_tool/' + f, os.path.join(ROOT, 'tools', 'shader_tool', f)))
    for rel, src in shader_tool:
        if not os.path.isfile(src):
            problems.append('the shader tool: missing %s (%s)' % (rel, src))

    name = 'ncaa14-nx-%s' % a.version
    out = os.path.join(ROOT, a.out, name)
    if os.path.exists(out):
        shutil.rmtree(out)
    sd = os.path.join(out, 'COPY_TO_SD', 'switch', 'ncaa14-nx')
    os.makedirs(sd)
    shutil.copyfile(nro, os.path.join(sd, 'ncaa14-nx.nro'))
    shutil.copyfile(os.path.join(ROOT, a.toml), os.path.join(sd, 'ncaa14.toml'))
    for src, dst in (('docs/release/README.txt', 'README.txt'), ('docs/release/INSTALL.txt', 'INSTALL.txt'),
                     ('LICENSE', 'LICENSE'), ('THIRD_PARTY_NOTICES.md', 'THIRD_PARTY_NOTICES.md')):
        shutil.copyfile(os.path.join(ROOT, src), os.path.join(out, dst))
    for rel, src in shader_tool:
        if os.path.isfile(src):
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            shutil.copyfile(src, os.path.join(out, rel))
    tgz = os.path.join(out, 'source_%s.tgz' % commit)
    archive = git('archive', '--format=tar.gz', '--prefix=ncaa14-nx-%s/' % commit, 'HEAD')
    open(tgz, 'wb').write(archive)
    debug_elf = os.path.join(ROOT, a.out, '%s-debug.elf' % name)
    if os.path.isfile(elf):
        shutil.copyfile(elf, debug_elf)

    # The source archive: no game file, no personal detail in any text file of the port's own (the thirdparty folders
    # are upstream projects as published: their test paths and authors' addresses are theirs).
    emails = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as t:
        for m in t.getmembers():
            if not m.isfile():
                continue
            if GAME_NAMES.search(m.name) and '/thirdparty/' not in m.name:
                problems.append('source archive: a game file name: %s' % m.name)
            if '/thirdparty/' in m.name:
                continue
            if os.path.splitext(m.name)[1].lower() in ('.ico', '.png', '.jpg', '.jpeg', '.bmp', '.icns') and \
                    hashlib.sha256(t.extractfile(m).read()).hexdigest() in OLD_ARTWORK:
                problems.append('source archive: the base\'s game artwork (Beautiful Katamari\'s cover): %s' % m.name)
            if os.path.splitext(m.name)[1].lower() in TEXT_EXT and m.size < (8 << 20):
                personal(t.extractfile(m).read(), 'source:' + m.name, problems, emails=emails)

    expected = {'COPY_TO_SD/switch/ncaa14-nx/ncaa14-nx.nro', 'COPY_TO_SD/switch/ncaa14-nx/ncaa14.toml', 'README.txt',
                'INSTALL.txt', 'LICENSE', 'THIRD_PARTY_NOTICES.md', os.path.basename(tgz)} | {r for r, _ in shader_tool}
    sums = []
    for dirpath, _, files in os.walk(out):
        for f in files:
            path = os.path.join(dirpath, f)
            rel = os.path.relpath(path, out).replace('\\', '/')
            if rel not in expected:
                problems.append('package: an unexpected file: %s' % rel)
            if GAME_NAMES.search(rel) or PACKAGE_SHADER_NAMES.search(rel):
                problems.append('package: a game file name: %s' % rel)
            if PACKAGE_DXC_NAMES.search(rel):
                problems.append('package: Microsoft\'s DirectX Shader Compiler (the tool downloads it): %s' % rel)
            data = open(path, 'rb').read()
            if data[:4] == b'BDKG':
                problems.append('package: a shader package (BDKG): %s' % rel)
            if rel.endswith(('.nro', '.exe', '.dll')):
                personal(nro_strings(data), rel + ' (strings)', problems, binary=True)
            elif not rel.endswith('.tgz'):
                personal(data, rel, problems)
            sums.append('%s  %s' % (hashlib.sha256(data).hexdigest(), rel))
    open(os.path.join(out, 'SHA256SUMS.txt'), 'w', encoding='ascii', newline='\n').write('\n'.join(sorted(sums)) + '\n')

    print('%s: %s (commit %s)' % (name, out, commit))
    if emails:
        print('e-mail addresses in the source (upstream copyright headers? check each is not a personal one):')
        for e, n in sorted(emails.items(), key=lambda x: -x[1]):
            print('  %5d  %s' % (n, e.decode(errors='replace')))
    for line in sorted(sums):
        print('  ' + line)
    if problems:
        print('\nNOT READY: %d problem(s):' % len(problems))
        for p in problems[:200]:
            print('  ' + p)
        sys.exit(1)
    print('\nready: every check passed (still read README/INSTALL once more before publishing)')


if __name__ == '__main__':
    main()
