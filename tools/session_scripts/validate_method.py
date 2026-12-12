"""Is the early-START method (bisect_start.py from nx51) able to see the START bug at all? One run with every bulk copy
on (known bad with the old method: nx31-nx33, nx41). Usage: python validate_method.py NAME"""
import re
import sys

src = open(__file__.replace('validate_method.py', 'bisect_start.py'), encoding='utf-8').read()
src = src[:src.rindex('\nmain()')]
exec(compile(src, 'bisect_start.py', 'exec'))
all_copies = [m.group(1) for m in (re.match(r'([0-9A-F]{8}) ', l) for l in
              open(ROOT + '/app/src/cpu/hot/localized_bulk.txt', encoding='utf-8')) if m]
name = sys.argv[1]
r = run_step(name, set(all_copies), all_copies)
log(f'{name}: method check, every copy on: {r} (bad = the early-START method sees the bug)')
