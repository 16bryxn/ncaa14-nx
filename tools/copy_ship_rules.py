#!/usr/bin/env python3
"""ncaa14-nx (2026-12-10, docs/findings.md 29): a machine copy ships only if it was verified.

  python tools/copy_ship_rules.py [--level whole|indirect|sys] [--guard-log LOG ...] [--min-compared 100]
                                  [--write] [--tsv out/copy_rules.tsv]

Rule 1: no copy whose guarded call can stop at a system or import call. Each copy's header
(app/generated/hot/n_X.h, "Real calls, which a guarded call cannot repeat") names the calls where the guard stops,
with the reason. --level picks how strict this is:
  sys       leave out the copies with a system or import call, direct or under a callee (Xam/Ke imports, the time
            base, setjmp/longjmp, host memory, MMIO)
  indirect  and the ones with an indirect call (its target is unknown and may be an import; the guard stops there too)
  whole     and the ones with any real call: only copies the guard compares whole on every path (the default)
Rule 2: no copy a verify run did not reach and compare. Each --guard-log is one source: a guard run's log with
banjo_hot_bulk_lines = true ('[hot] bulk reached sub_X on: N compared, M not comparable'), or several runs of the
same platform joined by commas (a route split over runs: their counts are added). A copy must have at least
--min-compared whole calls compared in EVERY source given, so give both a PC verify source and a Switch guard source
(tools/build_switch_guard.bat; rule 3) when there is one. With no log, rule 2 is not applied (said so).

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
    for path in spec.split(','):
        got = {}
        for l in open(path, encoding='utf-8', errors='replace'):
            m = re.search(r'bulk reached sub_([0-9A-F]{8}) \w+: (\d+) compared, (\d+) not comparable', l)
            if m:
                got[m.group(1)] = (int(m.group(2)), int(m.group(3)))  # the counts only grow: the last line wins
        if not got:
            sys.exit(f'{path}: no "[hot] bulk reached" lines (the run needs banjo_hot_bulk_lines = true)')
        for a, (c, n) in got.items():
            total[a] += c
            nc[a] += n
    return {a: (total[a], nc[a]) for a in total}


def guest_samples():
    import switch_hot_bulk as shb
    guest = 0
    for prof, elf in PROFILES:
        _, per_thread, _ = shb.parse(os.path.join(ROOT, prof), os.path.join(ROOT, elf), 0)
        guest += sum(v for c in per_thread.values() for (kind, _), v in c.items() if kind != 'host')
    return guest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--level', choices=('whole', 'indirect', 'sys'), default='whole')
    ap.add_argument('--guard-log', action='append', default=[])
    ap.add_argument('--min-compared', type=int, default=100)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--tsv', default=os.path.join(ROOT, 'out', 'copy_rules.tsv'))
    a = ap.parse_args()

    logs = [(p.split(',')[0] + (f' (+{p.count(",")} more)' if ',' in p else ''), guard_counts(p))
            for p in a.guard_log]
    lines = open(BULK, encoding='utf-8').read().splitlines()
    rows = []  # (index, addr, opts, what, samples, class, reasons, verdict)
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
        fail = []
        if reasons is None:
            fail.append('no copy header')
        elif ORDER[cls] > LEVEL_MAX[a.level]:
            fail.append({'sys': 'a system or import call', 'indirect': 'an indirect call',
                         'other': 'a call the guard cannot repeat'}[cls])
        for p, g in logs:
            n = g.get(addr, (0, 0))[0]
            if n < a.min_compared:
                fail.append(f'{n} whole calls compared in {os.path.basename(p)}')
        rows.append((i, addr, opts, what, int(s.group(1)) if s else 0, cls, reasons or [], fail, hand_off))

    guest = guest_samples()
    by = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        by[r[5]][0] += 1
        by[r[5]][1] += r[4]
    total = sum(r[4] for r in rows)
    print(f'{len(rows)} copies, {100 * total / guest:.1f}% of the guest-code samples ({guest})')
    for cls in ('none', 'other', 'indirect', 'sys'):
        print(f'  {cls:9s} {by[cls][0]:5d} copies, {100 * by[cls][1] / guest:5.1f}%')
    keep = [r for r in rows if not r[7] and not r[8]]
    print(f'pass (level {a.level}; rule 2 ' +
          (f'at {a.min_compared} whole calls in {len(logs)} log(s)' if logs else 'NOT applied: no guard log') +
          f'): {len(keep)} copies, {100 * sum(r[4] for r in keep) / guest:.1f}% of the guest-code samples')

    with open(a.tsv, 'w', encoding='utf-8') as f:
        f.write('address\tsamples\tclass\t' + ''.join(f'compared:{os.path.basename(p)}\t' for p, _ in logs) +
                'fails\treal calls\n')
        for r in sorted(rows, key=lambda r: -r[4]):
            f.write(f'{r[1]}\t{r[4]}\t{r[5]}\t' + ''.join(f'{g.get(r[1], (0, 0))[0]}\t' for _, g in logs) +
                    ('; '.join(r[7]) or ('off by hand' if r[8] else 'ships')) + '\t' + '; '.join(r[6]) + '\n')
    print('table:', os.path.relpath(a.tsv, ROOT))

    if a.write:
        for i, addr, opts, what, _, _, _, fail, hand_off in rows:
            if hand_off:
                continue
            opts = [o for o in opts if o != 'off']
            if fail:
                opts.insert(0, 'off')
                what = f'unverified: {", ".join(fail)}; {what}'
            lines[i] = ' '.join([addr] + opts + [what])
        with open(BULK, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        print(f'wrote {os.path.relpath(BULK, ROOT)}: {len(rows) - len(keep)} copies off (the next post_codegen '
              f'applies it)')


main()
