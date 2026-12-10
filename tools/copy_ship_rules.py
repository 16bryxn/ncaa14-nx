#!/usr/bin/env python3
"""ncaa14-nx (2026-12-10, docs/findings.md 29): a machine copy ships only if it was verified.

  python tools/copy_ship_rules.py [--level whole|indirect|sys|all] [--guard-log LOG ...] [--min-compared 100]
                                  [--write] [--tsv out/copy_rules.tsv]

The guard never compares past a copy's real call (an indirect call, an import, a hooked or non-generated function):
both forms stop there and only their stores before the stop are compared (app/src/cpu/banjo_hot_guest.cpp, THE
GUARD). So a copy is verified on what the runs saw only where its guarded calls ran whole.
Rule 1, the classes: each copy's header (app/generated/hot/n_X.h, "Real calls, which a guarded call cannot repeat")
names the calls where the guard stops, with the reason:
  none      no real call: every path can be compared whole
  other     real calls only into app hooks, non-generated functions, too-large call trees
  indirect  an indirect call (its target is unknown and may be an import)
  sys       a system or import call, direct or under a callee (Xam/Ke imports, the time base, setjmp/longjmp, host
            memory, MMIO)
--level is the least strict class allowed in: whole (none only), indirect (none + other), sys (+ indirect), all (any
class: the measurement alone decides). Default: all with guard logs (the user's rule, 2026-12-10: the least strict
level that is still fully verified), whole without them.
Rule 2, measured: each --guard-log is one source, either a guard run's log with banjo_hot_bulk_lines = true
('[hot] bulk reached sub_X on: N compared, M not comparable'), or several runs of the same platform joined by
commas (a route split over runs: their counts are added). One run's rotated log files are joined by '+'
(a.log+a.1.log: the counts only grow, so each copy's highest is taken). In EVERY source a copy needs at least --min-compared
guarded calls compared whole, and NONE stopped at a real call (M = 0: no guarded call reached the code after one).
Give both a PC verify source and a Switch guard source (tools/build_switch_guard.bat; rule 3). With no log, rule 2
is not applied (said so) and only level whole can be used.

--write marks every copy that fails with `off` in app/src/cpu/hot/localized_bulk.txt, so it stays generated code. Its
hook, key and header remain, so a later verify can turn it on again with banjo_cpu_native_sub_X = true. It also
takes `off` away from copies that now pass. A copy someone marked off by hand ('off' with no 'unverified:' note) is
left alone. --write changes the list post_codegen.py reads: the next post_codegen (about 52 min) applies it.
Shares are of the guest-code samples in the console profiles the list was made from (out/hot_profiles).
"""
import argparse
import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

BULK = os.path.join(ROOT, 'app', 'src', 'cpu', 'hot', 'localized_bulk.txt')
HOT = os.path.join(ROOT, 'app', 'generated', 'hot')
PROFILES = (('out/hot_profiles/hot_run3.log', 'out/console_pkg/run3/ncaa14-nx.elf'),
            ('out/hot_profiles/hot_run4.log', 'out/console_pkg/run4/ncaa14-nx.elf'))
SYS = re.compile(r'calls __imp__|REX_QUERY_TIMEBASE|host function|REX_MM_|loadFromHost|storeFromGuest')
LINE = re.compile(r'^([0-9A-F]{8})((?: (?:off|key|closure|member|inline)(?:=\S+)?)*) (.*)$')
NOTE = re.compile(r'^unverified: [^;]*; ')
SAMPLES = re.compile(r'(\d+) console samples')
ORDER = {'none': 0, 'other': 1, 'indirect': 2, 'sys': 3}
LEVEL_MAX = {'whole': 0, 'indirect': 1, 'sys': 2}


def real_calls(addr):
    p = os.path.join(HOT, f'n_{addr}.h')
    if not os.path.isfile(p):
        return None
    out, inreal = [], False
    with open(p, encoding='utf-8', errors='replace') as f:
        for k, l in enumerate(f):
            if l.startswith('// Real calls'):
                inreal = True
            elif inreal and l.startswith('//   '):
                out.append(l[5:].strip())
            elif inreal or k > 40:
                break
    return out


def classify(reasons):
    if any(SYS.search(r) for r in reasons):
        return 'sys'
    if any('indirect call' in r for r in reasons):
        return 'indirect'
    return 'other' if reasons else 'none'


def guard_counts(spec):
    """One source: a log, or several runs of one platform joined by commas (their counts added up)."""
    total = collections.Counter()
    nc = collections.Counter()
    for run in spec.split(','):
        got = {}
        for path in run.split('+'):  # one run's log files (a rotated log): its counts only grow, the highest wins
            for l in open(path, encoding='utf-8', errors='replace'):
                m = re.search(r'bulk reached sub_([0-9A-F]{8}) \w+: (\d+) compared, (\d+) not comparable', l)
                if m:
                    c, n = int(m.group(2)), int(m.group(3))
                    o = got.get(m.group(1), (0, 0))
                    got[m.group(1)] = (max(o[0], c), max(o[1], n))
        if not got:
            sys.exit(f'{run}: no "[hot] bulk reached" lines (the run needs banjo_hot_bulk_lines = true)')
        for a, (c, n) in got.items():
            total[a] += c
            nc[a] += n
    return {a: (total[a], nc[a]) for a in total}


def check_counts(spec):
    """A check source (the user's decision, 2026-12-10: the PC measures, the Switch checks): runs joined by ',', one
    run's rotated files by '+'. Returns (the copies with a [hot] DIFFERENCE line, copies reached, the differences
    and calls compared the runs' last summary lines give, merged-load differences)."""
    diff, reached, total_diff, compared, merged = set(), set(), 0, 0, 0
    for run in spec.split(','):
        last = None
        for path in run.split('+'):
            for l in open(path, encoding='utf-8', errors='replace'):
                m = re.search(r'\[hot\] DIFFERENCE (sub_[0-9A-F]{8}) ', l)
                if m:
                    diff.add(m.group(1)[4:])
                if '[hot] DIFFERENCE merged load' in l:
                    merged += 1
                m = re.search(r'bulk reached sub_([0-9A-F]{8}) ', l)
                if m:
                    reached.add(m.group(1))
                if 'native copies:' in l and 'differences:' in l:
                    t = l[:24]
                    if last is None or t >= last[0]:
                        last = (t, l)
        if last:
            m = re.search(r'(\d+) calls compared so far', last[1])
            compared += int(m.group(1)) if m else 0
            m = re.search(r'differences: (\d+)', last[1])
            total_diff += int(m.group(1)) if m else 0
    return diff, reached, total_diff, compared, merged


def guest_samples():
    import switch_hot_bulk as shb
    guest = 0
    for prof, elf in PROFILES:
        _, per_thread, _ = shb.parse(os.path.join(ROOT, prof), os.path.join(ROOT, elf), 0)
        guest += sum(v for c in per_thread.values() for (kind, _), v in c.items() if kind != 'host')
    return guest


LEVELS = ('whole', 'indirect', 'sys', 'all')
LEVEL_MAX['all'] = 3  # every class: the measurement alone decides


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--level', choices=LEVELS, default=None,
                    help='the least strict class allowed (default: all with guard logs, whole without)')
    ap.add_argument('--guard-log', action='append', default=[])
    ap.add_argument('--check-log', action='append', default=[],
                    help='a check source (the Switch guard runs): a copy with a [hot] DIFFERENCE there fails; no counts')
    ap.add_argument('--min-compared', type=int, default=100)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--tsv', default=os.path.join(ROOT, 'out', 'copy_rules.tsv'))
    a = ap.parse_args()
    level = a.level or ('all' if a.guard_log else 'whole')
    if level != 'whole' and not a.guard_log:
        sys.exit(f'--level {level} needs guard logs: without them only the copies with no real call are checked whole')

    logs = [(p.split(',')[0] + (f' (+{p.count(",")} more)' if ',' in p else ''), guard_counts(p))
            for p in a.guard_log]
    # A guard difference fails a copy in a measuring source too (findings 30: pc1's 13 copies).
    log_diffs = [(lbl, check_counts(p)[0]) for (lbl, _), p in zip(logs, a.guard_log)]
    for lbl, d in log_diffs:
        print(f'guard source {lbl}: {len(d)} copies with a guard difference: {" ".join(sorted(d))}')
    checks = [(p.split(',')[0] + (f' (+{p.count(",")} more)' if ',' in p else ''), check_counts(p))
              for p in a.check_log]
    for p, (d, reached, nd, comp, merged) in checks:
        print(f'check source {p}: {len(reached)} copies reached, {comp} calls compared, {nd} differences '
              f'({len(d)} copies named), {merged} merged-load differences')
    lines = open(BULK, encoding='utf-8').read().splitlines()
    rows = []
    for i, l in enumerate(lines):
        m = LINE.match(l)
        if not m:
            continue
        addr, opts, what = m.group(1), m.group(2).split(), m.group(3)
        hand_off = 'off' in opts and not NOTE.match(what)
        what = NOTE.sub('', what)
        s = SAMPLES.search(what)
        reasons = real_calls(addr)
        cls = classify(reasons) if reasons is not None else 'sys'  # no header: nothing checked
        # Rule 2, measured: in every source at least --min-compared guarded calls compared whole and NONE stopped at
        # a real call (the guard compares nothing past one: its stores before the stop only).
        measured = []
        for p, g in logs:
            c, nc = g.get(addr, (0, 0))
            if c < a.min_compared:
                measured.append(f'{c} whole calls compared in {os.path.basename(p)}')
            if nc:
                measured.append(f'{nc} guarded calls stopped at a real call in {os.path.basename(p)}')
        for p, d in log_diffs:
            if addr in d:
                measured.append(f'a guard difference in {os.path.basename(p)}')
        for p, (d, _, _, _, _) in checks:
            if addr in d:
                measured.append(f'a guard difference in {os.path.basename(p)}')
        if reasons is None:
            measured.insert(0, 'no copy header')
        rows.append(dict(i=i, addr=addr, opts=opts, what=what, n=int(s.group(1)) if s else 0, cls=cls,
                         reasons=reasons or [], measured=measured, hand_off=hand_off))

    def fails(r, lv):
        f = []
        if ORDER[r['cls']] > LEVEL_MAX[lv]:
            f.append({'sys': 'a system or import call', 'indirect': 'an indirect call',
                      'other': 'a call the guard cannot repeat'}[r['cls']])
        return f + r['measured']

    guest = guest_samples()
    pct = lambda rs: 100 * sum(r['n'] for r in rs) / guest
    print(f'{len(rows)} copies, {pct(rows):.1f}% of the guest-code samples ({guest} in the console profiles)')
    print('class      copies  share   ' + ('measured whole (rule 2)' if logs else '(rule 2 not applied: no guard log)'))
    for cls in ('none', 'other', 'indirect', 'sys'):
        rs = [r for r in rows if r['cls'] == cls]
        ok = [r for r in rs if not r['measured'] and not r['hand_off']]
        print(f'  {cls:9s} {len(rs):5d} {pct(rs):5.1f}%' + (f'   {len(ok):5d} copies {pct(ok):5.1f}%' if logs else ''))
    print('level      ships   share')
    for lv in LEVELS:
        if lv != 'whole' and not logs:
            continue
        ok = [r for r in rows if not fails(r, lv) and not r['hand_off']]
        if not logs:
            ok = [r for r in rows if ORDER[r['cls']] == 0 and not r['hand_off']]
        print(f'  {lv:9s} {len(ok):5d} {pct(ok):5.1f}%' + ('   <- used' if lv == level else ''))
    if not logs:
        print('  (indirect, sys, all: need guard logs; rule 2 NOT applied)')

    with open(a.tsv, 'w', encoding='utf-8') as f:
        f.write('address\tsamples\tclass\t' + ''.join(f'compared:{os.path.basename(p)}\tstopped:{os.path.basename(p)}\t'
                                                   for p, _ in logs) + 'verdict\treal calls\n')
        for r in sorted(rows, key=lambda r: -r['n']):
            fl = fails(r, level) if logs else ([] if ORDER[r['cls']] == 0 else fails(r, 'whole'))
            f.write(f"{r['addr']}\t{r['n']}\t{r['cls']}\t" +
                    ''.join(f"{g.get(r['addr'], (0, 0))[0]}\t{g.get(r['addr'], (0, 0))[1]}\t" for _, g in logs) +
                    ('; '.join(fl) or ('off by hand' if r['hand_off'] else 'ships')) + '\t' + '; '.join(r['reasons']) + '\n')
    print('table:', os.path.relpath(a.tsv, ROOT))

    if a.write:
        n_off = 0
        for r in rows:
            if r['hand_off']:
                continue
            fl = fails(r, level) if logs else ([] if ORDER[r['cls']] == 0 else fails(r, 'whole'))
            opts = [o for o in r['opts'] if o != 'off']
            what = r['what']
            if fl:
                opts.insert(0, 'off')
                what = f'unverified: {", ".join(fl)}; {what}'
                n_off += 1
            lines[r['i']] = ' '.join([r['addr']] + opts + [what])
        with open(BULK, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        print(f'wrote {os.path.relpath(BULK, ROOT)} at level {level}: {n_off} copies off as unverified (the next '
              f'post_codegen applies it)')


main()
