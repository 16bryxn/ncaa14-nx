"""Findings 29, rule 3: the guard on the Switch build itself (app/out/switch-guard: guard forms ON, copies hooked).
The dense guard (banjo_hot_guard_calls = 4000, banjo_hot_guard_period = 64) and a line per reached bulk copy
(banjo_hot_bulk_lines). The route: START from the end of the boot's loading screen to the main menu (emu_drive),
then A about every 6 s: PLAY NOW, the team select, the game's load, and plays called in the game.

  python guard_run.py NAME SECONDS
"""
import sys
import time

import emu_drive as ed

name, seconds = sys.argv[1], int(sys.argv[2])
calls = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
period = int(sys.argv[4]) if len(sys.argv) > 4 else 64
LOG = ed.ROOT + '/out/guard_switch.log'


def log(msg):
    line = time.strftime('%H:%M:%S ') + f'{name}: ' + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


base = [l for l in open(ed.ROOT + '/out/emu_nx40.toml', encoding='utf-8').read().splitlines()
        if l and not l.startswith('#') and not l.startswith('banjo_cpu_native_sub_')]
toml = f'{ed.ROOT}/out/emu_{name}.toml'
with open(toml, 'w', encoding='utf-8') as f:
    f.write(f'# {name} (guard_run.py): the Switch guard build, every bulk copy on, the dense guard, per-copy lines\n')
    f.write('\n'.join(base) + '\n')
    f.write(f'banjo_hot_guard_calls = {calls}\nbanjo_hot_guard_period = {period}\nbanjo_hot_bulk_lines = true\n')
pid, proc, start = ed.launch(name, toml, seconds, build='switch-guard')
if not pid:
    log('Ryujinx did not start')
    sys.exit(1)
log(f'started pid {pid}')
ok, s = ed.to_menu(start, proc, log, timeout_s=900)
log(f'menu: {ok} at {s} s; A every 6 s from now')
while proc.poll() is None and time.time() - start < seconds - 5:
    ed.send('0:A@3r')
    time.sleep(6)
put_back = ed.stop(pid, proc, name)
log(f'done; the toml put back: {put_back}')
