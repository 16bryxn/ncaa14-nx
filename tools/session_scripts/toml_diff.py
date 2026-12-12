"""Keys of a toml whose value differs from their cvar's default in the sources: key, toml value, default, file."""
import glob
import re
import sys

toml, roots = sys.argv[1], sys.argv[2:]
vals = {}
with open(toml, encoding='utf-8') as f:
    for line in f:
        line = line.split('#', 1)[0].strip()
        m = re.match(r'^([A-Za-z0-9_]+)\s*=\s*(.+)$', line)
        if m:
            vals[m.group(1)] = m.group(2).strip()
RE = re.compile(r'REXCVAR_DEFINE_(BOOL|INT32|UINT32|DOUBLE|FLOAT|STRING|INT64|UINT64)\(\s*([A-Za-z0-9_]+)\s*,\s*([^,]+),')
defs = {}
for root in roots:
    for path in glob.glob(root + '/**/*.cpp', recursive=True) + glob.glob(root + '/**/*.h', recursive=True) + \
            glob.glob(root + '/**/*.cc', recursive=True):
        try:
            text = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        for m in RE.finditer(text):
            defs.setdefault(m.group(2), (m.group(3).strip(), path))
for k, v in vals.items():
    d = defs.get(k)
    if not d:
        print(f'{k} = {v}   (no definition found)')
        continue
    dv = d[0].strip('"')
    vv = v.strip('"')
    if dv.lower() != vv.lower() and not (dv.endswith('.0') and dv[:-2] == vv) and not (dv.endswith('f') and dv[:-1] == vv):
        print(f'{k} = {v}   default {d[0]}   {d[1]}')
