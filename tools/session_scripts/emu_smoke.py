"""Smoke test of another build folder: boot with START to the main menu, stay until SECONDS, stop, clean up.

  python emu_smoke.py NAME TOML SECONDS BUILD
"""
import sys
import time

import emu_drive as ed

name, toml, seconds, build = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]


def log(msg):
    print(time.strftime('%H:%M:%S ') + f'{name}: ' + msg, flush=True)


pid, proc, start = ed.launch(name, toml, seconds + 120, build=build)
log(f'started Ryujinx pid {pid} ({build})')
ok, s = ed.to_menu(start, proc, log, timeout_s=500)
log(f'menu: {ok} at {s} s')
while proc.poll() is None and time.time() - start < seconds:
    time.sleep(5)
log(f'running at the end: {proc.poll() is None} ({int(time.time() - start)} s)')
log(f'stopped; toml put back: {ed.stop(pid, proc, name)}')
