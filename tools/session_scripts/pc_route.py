"""Findings 29, rule 2 on the PC (the user's decision: the PC measures, the Switch checks). One PC run (tools/run_pc.ps1,
the copies hooked) with the guard on the first 4000 calls of each thread and then 1 in 16, a line per reached bulk copy,
and the live input file. The route 'playnow': START every 2 s from the end of the boot's loading screen to the main menu,
then A every 6 s (PLAY NOW, the team select, the game, plays called). Other routes are steered by hand through the
live file (out/pc_live_input.txt).

  python pc_route.py NAME SECONDS [playnow|manual]
"""
import os
import re
import subprocess
import sys
import time

import emu_drive as ed

ed.CAPS = 'D:/ncaa14/ncaa14-nx/app/out/pc/capturas'
ed.LIVE = 'D:/ncaa14/ncaa14-nx/out/pc_live_input.txt'
name, seconds = sys.argv[1], int(sys.argv[2])
route = sys.argv[3] if len(sys.argv) > 3 else 'playnow'
keys = sys.argv[4] if len(sys.argv) > 4 else ('--banjo_hot_guard_calls=4000 --banjo_hot_guard_period=16 '
                                               '--banjo_hot_bulk_lines=true')
LOG = ed.ROOT + '/out/pc_routes.log'


def log(msg):
    line = time.strftime('%H:%M:%S ') + f'{name}: ' + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


open(ed.LIVE, 'w').close()
extra = f'{keys} --input_script_live={ed.LIVE}'
start = time.time()
p = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ed.ROOT + '/tools/run_pc.ps1',
                      '-Seconds', str(seconds), '-Name', name, '-Every', '4', '-Max', '2000', '-Visible',
                      '-Extra', extra], cwd=ed.ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
pid = None
for line in p.stdout:
    m = re.search(r'started pid (\d+)', line)
    if m:
        pid = int(m.group(1))
        break
log(f'started pid {pid} (route {route})')
if route == 'playnow':
    ok, s = ed.to_menu(start, p, log, timeout_s=900)
    log(f'menu: {ok} at {s} s; A every 6 s from now')
    while p.poll() is None and time.time() - start < seconds - 5:
        ed.send('0:A@3r')
        time.sleep(6)
else:
    ok, s = ed.to_menu(start, p, log, timeout_s=900)
    log(f'menu: {ok} at {s} s; steered by hand from now (out/pc_live_input.txt)')
rest = p.stdout.read()
p.wait()
log('done: ' + ' | '.join(l for l in rest.splitlines() if l.strip())[:300])
