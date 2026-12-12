"""Lay out shader_tool/ as tools/package_release_ncaa14.py does (scripts, bin, the .bat and README), into argv[1].
Licences are skipped (the DXC ones are not here yet). For testing the release layout of the PC shader tool."""
import os
import shutil
import sys

ROOT = 'D:/ncaa14/ncaa14-nx'
sys.path.insert(0, ROOT + '/tools')
import package_release_ncaa14 as p  # noqa: E402

out = sys.argv[1]
if os.path.exists(out):
    sys.exit('exists: ' + out)
items = [('tools/' + f, os.path.join(ROOT, 'tools', f)) for f in p.SHADER_TOOL_SCRIPTS]
items += [('bin/' + f, os.path.join(ROOT, src)) for f, src in p.SHADER_TOOL_BIN]
items += [(f, os.path.join(ROOT, 'tools', 'shader_tool', f)) for f in ('Make shaders.bat', 'README.txt')]
for rel, src in items:
    dst = os.path.join(out, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
print(len(items), 'files in', out)
