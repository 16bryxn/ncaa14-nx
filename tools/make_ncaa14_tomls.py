#!/usr/bin/env python3
"""ncaa14-nx (2026-12-07): the package's tomls for NCAA Football 14, in place of katamari-nx's make_katamari_tomls.py.

  apply(text, keys)   sets keys in a toml's text (in place where the top level has them, else before the first
                      [section]): used by tools/make_emu_toml.py and tools/make_test_toml.py.

The package's renut.toml / renut_play.toml / renut_ab.toml and app/ncaa14_switch*.toml are written for this game at
the packaging step (docs/ncaa14-notes.md, "Package"); main() writes them from the shipped base toml once that exists.
"""
import argparse
import os
import re
import sys


def apply(text, keys):
    """Sets each key: in place where the base has it at the top level, else before the first [section] (banjo-nx's
    [input_p1] / [input_p2] stay last: a key after a table header belongs to that table)."""
    first_section = re.search(r'^\[', text, re.M)
    top_end = first_section.start() if first_section else len(text)
    for k, v in keys.items():
        pat = re.compile(r'^(\s*)' + re.escape(k) + r'\s*=.*$', re.M)
        m = pat.search(text, 0, top_end)
        if m:
            text = text[:m.start()] + f'{m.group(1)}{k} = {v}' + text[m.end():]
        else:
            text = text[:top_end].rstrip('\n') + f'\n{k} = {v}\n\n' + text[top_end:]
        first_section = re.search(r'^\[', text, re.M)
        top_end = first_section.start() if first_section else len(text)
    return text


# renut_play.toml: renut.toml with the diagnostics off; renut_ab.toml: an in-run A/B with 30 s halves and a target
# that does nothing (69: katamari-nx's natives, none in this port) as the control.
PLAY = {'banjo_renut_thread_diag': 'false', 'banjo_diag_runtime_census': 'false'}
AB = {'banjo_renut_ab': '"69"', 'banjo_renut_ab_half_s': '30'}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', required=True, help='the shipped renut.toml to derive the others from')
    ap.add_argument('--out', required=True, help='output folder')
    args = ap.parse_args()
    text = open(args.base, encoding='utf-8').read()
    os.makedirs(args.out, exist_ok=True)
    for name, keys in (('renut.toml', {}), ('renut_play.toml', PLAY), ('renut_ab.toml', AB)):
        with open(os.path.join(args.out, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(apply(text, keys))
        print('wrote', os.path.join(args.out, name))
    return 0


if __name__ == '__main__':
    sys.exit(main())
