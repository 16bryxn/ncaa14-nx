#!/usr/bin/env python3
"""ncaa14-nx (2026-12-07): the argument registers each hooked Direct3D function of NCAA Football 14 reads on entry
(arg_regs_compare.py's entry_reads over this tree's generated code), next to its handler's parameter list. The base's
arg_regs_compare.py compares with Katamari's generated tree, which the base does not ship; this lists one side and flags
the hooks to read by hand:
  MORE  the function reads an argument register past the handler's parameters (the handler drops an argument);
  FEWER the handler takes integer parameters the function never reads (LTCG may have dropped a constant argument: the
        handler then reads whatever the caller left there).
A read behind a skipped branch counts too, and a register first read after a call does not (first approximation).

  python -I tools/ncaa14_hook_arg_reads.py [--all]
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from renut_sigmatch import load_tree  # noqa: E402
from arg_regs_compare import entry_reads  # noqa: E402
import reg_liveness as rl  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu')
REPORT = os.path.join(ROOT, 'out', 'renut_map', 'remap_report_ncaa14.txt')


def handler_params(sources, name):
    base = name.split('<')[0]
    pat = re.compile(r'^[A-Za-z_][\w:<>\s\*&]*\b' + re.escape(base) + r'\s*\(([^)]*)\)\s*\{', re.M)
    for text in sources:
        m = pat.search(text)
        if m:
            ps = [p.strip() for p in m.group(1).replace('\n', ' ').split(',') if p.strip()]
            return ps
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    T = load_tree(os.path.join(ROOT, 'app', 'generated'))
    sources = []
    for p in glob.glob(os.path.join(GPU, '**', '*.cpp'), recursive=True):
        sources.append(open(p, encoding='utf-8', errors='replace').read())
    flagged = 0
    for line in open(REPORT, encoding='utf-8'):
        m = re.match(r'(\S+)\s+(sub_[0-9A-F]{8}) -> (sub_[0-9A-F]{8})\s+(\S+?):', line)
        if not m:
            continue
        _, kat, target, handler = m.groups()
        if target not in T:
            print(f'NOFN  {target} {handler}: not in the generated tree')
            continue
        reads = entry_reads(T[target][4])
        names = rl.reg_names(reads)
        gprs = sorted(int(n[1:]) for n in names if n.startswith('r'))
        fprs = sorted(int(n[1:]) for n in names if n.startswith('f'))
        if handler == '(raw)':
            if a.all:
                print(f'raw   {target}: {" ".join(names) or "-"}')
            continue
        ps = handler_params(sources, handler)
        if ps is None:
            print(f'??    {target} {handler}: handler not found; reads {" ".join(names) or "-"}')
            continue
        ints = [p for p in ps if not re.search(r'\b(float|double|f32|f64)\b', p)]
        top = max(gprs) if gprs else 2
        tag = 'ok   '
        if top > 2 + len(ps):
            tag = 'MORE '
        elif len(ints) and gprs and (2 + len(ints)) > top and not handler.startswith(('SetRenderState', 'SetSamplerState')):
            tag = 'FEWER'
        elif len(ints) and not gprs and not handler.startswith(('SetRenderState', 'SetSamplerState')):
            tag = 'FEWER'
        if tag != 'ok   ':
            flagged += 1
        if tag != 'ok   ' or a.all:
            print(f'{tag} {target} {handler}({len(ps)}: {", ".join(ps)[:90]}): reads {" ".join(names) or "-"}')
    print(f'# {flagged} to read by hand', file=sys.stderr)


if __name__ == '__main__':
    main()
