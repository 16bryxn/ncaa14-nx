"""Timed driver (no screen check, for menus the classifier does not know, e.g. Revamped's): START every 3 s from
START_AT to MENU_AT seconds, then PLAY NOW -> EXHIBITION and A every 5 s until SECONDS; then stop and clean up.

  python emu_timed.py NAME TOML SECONDS BUILD [START_AT] [MENU_AT]
"""
import sys
import time

import emu_drive as ed

name, toml, seconds, build = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
start_at = int(sys.argv[5]) if len(sys.argv) > 5 else 60
menu_at = int(sys.argv[6]) if len(sys.argv) > 6 else 170
LOG = ed.ROOT + '/out/emu_check.log'


def log(msg):
    line = time.strftime('%H:%M:%S ') + f'{name}: ' + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


pid, proc, start = ed.launch(name, toml, seconds + 120, build=build)
log(f'started Ryujinx pid {pid} ({build}); START every 3 s from {start_at} s to {menu_at} s')


def alive():
    return proc.poll() is None


while alive() and time.time() - start < start_at:
    time.sleep(1)
while alive() and time.time() - start < menu_at:
    ed.send('0:START@30r')
    time.sleep(3)
if alive():
    log(f'at {int(time.time() - start)} s: PLAY NOW -> EXHIBITION, then A every 5 s')
    ed.send('0:A@30r')
    time.sleep(8)
    ed.send('0:RIGHT@30r')
    time.sleep(4)
while alive() and time.time() - start < seconds:
    ed.send('0:A@30r')
    time.sleep(5)
log(f'running at the end: {alive()} ({int(time.time() - start)} s)')
put_back = ed.stop(pid, proc, name)
log(f'stopped; toml put back: {put_back}')
