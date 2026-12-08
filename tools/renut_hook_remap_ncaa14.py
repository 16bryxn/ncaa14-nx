#!/usr/bin/env python3
"""ncaa14-nx (2026-12-07): moves Renut's hook table (app/src/renut_engine/gpu/d3d/hooks/*.cpp and gpu/guest/*.cpp, at
Beautiful Katamari's addresses, XDK 2.0.5632) to NCAA Football 14's functions (XDK 2.0.21250, LTCG). As
tools/renut_hook_remap_katamari.py did from N&B to Katamari; the evidence is in docs/ncaa14-notes.md ("Renut's
renderer at NCAA's addresses").

Sources, in this order:
  1. tools/renut_hook_map_ncaa14.txt: `<Katamari sub> <NCAA address or -> <evidence>` lines written by hand (they win;
     `-` = leave unhooked). An evidence text with `[hook=NAME]` binds that handler in place of the line's own (the
     later XDK's forms, e.g. D3D_LockSurface_unused_hook); `[raw]` keeps a raw hook raw.
  2. the state tables, record by record (tools/renut_state_map_ncaa14.txt: `<file:line> HOOK <Katamari addr>
     render|sampler <index> setter|getter -> <NCAA addr> (default ...)`).
Every other hook becomes BANJO_RENUT_UNHOOKED_* (compiled, registered nowhere): a Katamari address is another
function here. Two hooks may not take one address: the second is left unhooked and reported. Katamari's own raw
hooks with no counterpart (widescreen.cpp, its game code) are unhooked by the same rule.

  python -I tools/renut_hook_remap_ncaa14.py [--dry-run]
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = [os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu', 'd3d', 'hooks'),
        os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu', 'guest')]
LINE = re.compile(r'^(\s*)BANJO_RENUT_(UNHOOKED_)?(HOOK|HOOK_SHARED|HOOK_RAW|HOOK_RAW_SHARED)\((sub_[0-9A-F]{8})'
                  r'(?:,\s*([A-Za-z0-9_<>:]+))?\)(.*)$')
STATE = re.compile(r'^(\S+)\s+HOOK\s+([0-9A-F]{8})\s+(render|sampler)\s+(\d+)\s+(setter|getter)\s+->\s+([0-9A-F]{8})')
TAG = '// ncaa14-nx:'


def load():
    hand = {}
    for line in open(os.path.join(ROOT, 'tools', 'renut_hook_map_ncaa14.txt'), encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        kat, game, why = line.split(None, 2)
        why = why.strip()
        form = re.search(r'\[hook=([A-Za-z0-9_<>:]+)\]', why)
        hand[kat] = (None if game == '-' else f'sub_{game[-8:].upper()}', why, form.group(1) if form else None)
    states = {}
    for line in open(os.path.join(ROOT, 'tools', 'renut_state_map_ncaa14.txt'), encoding='utf-8'):
        m = STATE.match(line)
        if m:
            states[f'sub_{m.group(2)}'] = (f'sub_{m.group(6)}', f'{m.group(3)} state {m.group(4)} {m.group(5)} '
                                           '(the state tables 0x83E46C20 / 0x83E470E0)')
    return hand, states


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    hand, states = load()
    used = {}
    report = []
    counts = {'hand': 0, 'state': 0, 'unhooked': 0}
    for d in DIRS:
        for name in sorted(os.listdir(d)):
            if not name.endswith('.cpp'):
                continue
            path = os.path.join(d, name)
            text = open(path, encoding='utf-8', newline='').read()
            nl = '\r\n' if '\r\n' in text else '\n'
            lines = text.split(nl)
            changed = False
            for k, line in enumerate(lines):
                m = LINE.match(line)
                if not m:
                    continue
                indent, was_unhooked, kind, kat, handler, rest = m.groups()
                if kat == 'sub_BeginIndexedVertices':
                    continue
                # A line remapped before: its Katamari function is in the tag, so a rerun maps the same line again.
                done = re.search(TAG + r' Katamari (sub_[0-9A-F]{8})', rest)
                if done:
                    kat = done.group(1)
                target, why, form = None, None, None
                if kat in hand:
                    target, why, form = hand[kat]
                elif kat in states:
                    target, why = states[kat]
                else:
                    why = 'no counterpart placed'
                if target and target in used:
                    why = f'{target} already taken by {used[target]}'
                    target = None
                base_kind = {'HOOK_SHARED': 'HOOK', 'HOOK_RAW_SHARED': 'HOOK_RAW'}.get(kind, kind)
                raw = base_kind == 'HOOK_RAW'
                h = form or handler
                # Drop an earlier ncaa14-nx tag so a rerun rewrites it.
                rest = rest.split('  ' + TAG)[0]
                if target:
                    used[target] = kat
                    counts['hand' if kat in hand else 'state'] += 1
                    new = (f'{indent}BANJO_RENUT_HOOK_RAW({target}){rest}' if raw else
                           f'{indent}BANJO_RENUT_HOOK({target}, {h}){rest}')
                    new += f'  {TAG} Katamari {kat}, {why}'
                else:
                    counts['unhooked'] += 1
                    new = (f'{indent}BANJO_RENUT_UNHOOKED_HOOK_RAW({kat}){rest}' if raw else
                           f'{indent}BANJO_RENUT_UNHOOKED_HOOK({kat}, {handler}){rest}')
                    new += f'  {TAG} not hooked ({why})'
                report.append(f'{name:16s} {kat} -> {target or "-":12s} {h or "(raw)"}: {why}')
                if new != line:
                    lines[k] = new
                    changed = True
            if changed and not a.dry_run:
                open(path, 'w', encoding='utf-8', newline='').write(nl.join(lines))
    out = os.path.join(ROOT, 'out', 'renut_map', 'remap_report_ncaa14.txt')
    open(out, 'w', encoding='utf-8').write('\n'.join(report) + '\n')
    print(counts, 'report:', out)


if __name__ == '__main__':
    main()
