"""emu_check.py with a build folder: boot with START to the main menu, then PLAY NOW -> EXHIBITION and A every 5 s
(team select, the game, plays) until SECONDS, then stop and clean up.

  python emu_play.py NAME TOML SECONDS BUILD
"""
import sys
import time

import emu_drive as ed

name, toml, seconds, build = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
LOG = ed.ROOT + '/out/emu_check.log'


def log(msg):
    line = time.strftime('%H:%M:%S ') + f'{name}: ' + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


pid, proc, start = ed.launch(name, toml, seconds + 120, build=build)
log(f'started Ryujinx pid {pid} ({build})')
ok, s = ed.to_menu(start, proc, log, timeout_s=500)
log(f'menu: {ok} at {s} s')
if ok:
    time.sleep(6)
    ed.send('0:A@30r')        # PLAY NOW
    time.sleep(8)
    ed.send('0:RIGHT@30r')    # EXHIBITION
    time.sleep(4)
    log('PLAY NOW -> EXHIBITION; A every 5 s from now')
    while proc.poll() is None and time.time() - start < seconds:
        ed.send('0:A@30r')
        time.sleep(5)
alive = proc.poll() is None
log(f'running at the end: {alive} ({int(time.time() - start)} s)')
put_back = ed.stop(pid, proc, name)
log(f'stopped; toml put back: {put_back}')
