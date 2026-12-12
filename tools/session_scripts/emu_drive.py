"""Shared emulator-run driver (after the START bisect; the user's tip of 2026-12-10): no waiting for the intro videos.
Once the boot's LOADING screen (about 50-75 s) is gone, START every 2 s skips the intros and the title and reaches
the main menu (expected near 100 s instead of about 300 s). Stops pressing once the main menu shows.

  import emu_drive as ed
  pid, proc, start = ed.launch(name, toml, seconds)
  ok, s = ed.to_menu(start, proc, log)      # True and the capture second when the main menu showed
  ed.stop(pid, proc)                        # then the run script cleans up (logs, toml back, captures moved)
"""
import glob
import os
import re
import subprocess
import time

from PIL import Image, ImageChops, ImageStat

ROOT = 'D:/ncaa14/ncaa14-nx'
SD = 'D:/ncaa14/ryu-data/ncaa14/sdcard/switch/ncaa14-nx'
CAPS = SD + '/capturas'
LIVE = SD + '/live_input.txt'


def _bottom(p):
    return Image.open(p).convert('L').resize((1280, 720)).crop((0, 612, 1280, 720)).resize((128, 11))


def _whole(p):
    return Image.open(p).convert('L').resize((160, 90))


def _d(a, b):
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


MENU_B = _bottom(ROOT + '/out/emu_runs/nx33/captura_066_0277s.png')
TITLE_W = _whole(ROOT + '/out/emu_runs/nx40/captura_072_0302s.png')
LOADING_W = _whole(ROOT + '/out/emu_runs/nx39/captura_013_0058s.png')


def kind(p):
    if _d(_bottom(p), MENU_B) < 5:
        return 'menu'
    w = _whole(p)
    if _d(w, LOADING_W) < 8:
        return 'loading'
    if _d(w, TITLE_W) < 10:
        return 'title'
    return 'other'


def secs(p):
    m = re.search(r'_(\d+)s\.png$', p)
    return int(m.group(1)) if m else 0


def send(line):
    with open(LIVE, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def launch(name, toml, seconds, build='switch'):
    open(LIVE, 'w').close()  # the reader replays the file from line 1
    start = time.time()
    args = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ROOT + '/tools/run_ryujinx.ps1',
            '-Seconds', str(seconds), '-Name', name, '-Build', build]
    if toml:
        args += ['-Toml', toml]
    p = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        m = re.search(r'started Ryujinx pid (\d+)', line)
        if m:
            return int(m.group(1)), p, start
    p.wait()
    return None, p, start


def new_caps(start, seen):
    out = []
    for c in sorted(glob.glob(CAPS + '/captura_*.png')):
        if c not in seen and os.path.getmtime(c) >= start - 1:
            time.sleep(0.3)
            try:
                k = kind(c)
            except Exception:
                continue
            seen.add(c)
            out.append((c, k))
    return out


def to_menu(start, proc, log, timeout_s=240):
    """START every 2 s from the end of the loading screen until a main-menu capture (or timeout_s capture seconds)."""
    seen, loaded, pressing, t_last = set(), False, False, 0.0
    while proc.poll() is None:
        for c, k in new_caps(start, seen):
            s = secs(c)
            if k == 'menu':
                log(f'main menu at {s} s ({os.path.basename(c)})')
                return True, s
            if k == 'loading':
                loaded = True
            elif loaded and not pressing:
                pressing = True
                log(f'loading screen gone at {s} s: START every 2 s')
            if s > timeout_s:
                log(f'no main menu by {s} s')
                return False, s
        if pressing and time.time() - t_last >= 2:
            send('0:START@30r')
            t_last = time.time()
        time.sleep(0.5)
    return False, 0


def stop(pid, proc, name):
    if pid and proc.poll() is None:
        subprocess.run(['powershell', '-NoProfile', '-Command', f'Stop-Process -Id {pid} -Force'], capture_output=True)
    rest = proc.stdout.read()
    proc.wait()
    try:
        os.replace(LIVE, f'{ROOT}/out/emu_runs/{name}/live_input.txt')
    except OSError:
        pass
    open(LIVE, 'w').close()
    return 'put back' in rest
