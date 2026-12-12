"""Findings 28: which bulk copy makes the title screen ignore START on the Switch (build 33, copies hooked)?
Each step: one Ryujinx run (tools/run_ryujinx.ps1) with ONLY half of the candidates on (every other copy off by its
own key). From 230 s on, the live input file gets START when the capture is the title screen and A when it is the
attract video after a title (A skips it back to the title). The step is BAD (START ignored) when the title showed at
least 6 times with START sent and no main menu followed, GOOD when a main menu shows. BAD -> the culprit is in the half
that was on; GOOD -> in the other half. Log: out/bisect_start.log; state: out/bisect_start_state.txt (resumable).

  python bisect_start.py [--first-name 41]
"""
import glob
import os
import re
import subprocess
import sys
import time

from PIL import Image, ImageChops, ImageStat

ROOT = 'D:/ncaa14/ncaa14-nx'
SD = 'D:/ncaa14/ryu-data/ncaa14/sdcard/switch/ncaa14-nx'
CAPS = SD + '/capturas'
LIVE = SD + '/live_input.txt'
LOG = ROOT + '/out/bisect_start.log'
STATE = ROOT + '/out/bisect_start_state.txt'
BASE_KEYS = [l for l in open(ROOT + '/out/emu_nx40.toml', encoding='utf-8').read().splitlines()
             if l and not l.startswith('#') and not l.startswith('banjo_cpu_native_sub_')]


def log(msg):
    line = time.strftime('%H:%M:%S ') + msg
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def bottom(p):
    im = Image.open(p).convert('L').resize((1280, 720))
    return im.crop((0, 612, 1280, 720)).resize((128, 11))


def whole(p):
    return Image.open(p).convert('L').resize((160, 90))


def diff(a, b):
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


MENU_B = bottom(ROOT + '/out/emu_runs/nx33/captura_066_0277s.png')
TITLE_W = whole(ROOT + '/out/emu_runs/nx40/captura_072_0302s.png')
LOADING_W = whole(ROOT + "/out/emu_runs/nx39/captura_013_0058s.png")


def kind(p):
    if diff(bottom(p), MENU_B) < 5:
        return 'menu'
    if diff(whole(p), TITLE_W) < 10:
        return 'title'
    return 'other'


def secs(p):
    m = re.search(r'_(\d+)s\.png$', p)
    return int(m.group(1)) if m else 0


def send(line):
    with open(LIVE, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def run_step(name, on, all_copies):
    off = [a for a in all_copies if a not in on]
    toml = f'{ROOT}/out/emu_{name}.toml'
    with open(toml, 'w', encoding='utf-8') as f:
        f.write(f'# {name} (bisect_start.py, build 33, copies hooked): {len(on)} bulk copies on, {len(off)} off\n')
        f.write('\n'.join(BASE_KEYS) + '\n')
        f.write(''.join(f'banjo_cpu_native_sub_{a} = false\n' for a in off))
    open(LIVE, 'w').close()  # the reader replays the file from line 1: empty before every run
    start = time.time()
    p = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                          ROOT + '/tools/run_ryujinx.ps1', '-Seconds', '470', '-Name', name, '-Toml', toml],
                         cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    pid = None
    out_lines = []
    line = p.stdout.readline()
    while line:
        out_lines.append(line)
        m = re.search(r'started Ryujinx pid (\d+)', line)
        if m:
            pid = int(m.group(1))
            break
        line = p.stdout.readline()
    if pid is None:
        rest = p.stdout.read()
        p.wait()
        log(f'{name}: Ryujinx did not start: {"".join(out_lines + [rest])[-600:]}')
        return 'error'
    seen = set()
    titles = 0
    result = None
    # The original method (nx41-nx49), the only one that sees the bug: nx56 (START from the end of the loading screen)
    # and nx57 (A to skip the first attract video, START on the second title at 128 s) both reached the main menu with
    # every copy on. The title ignores START only after some minutes. From 230 s: START on each title capture, A on
    # the attract video after a title. Bad: six title captures with START, then the attract loop again.
    others = 0
    while result is None and p.poll() is None:
        time.sleep(1)
        for c in sorted(c for c in glob.glob(CAPS + '/captura_*.png') if os.path.getmtime(c) >= start - 1):
            if c in seen:
                continue
            seen.add(c)
            time.sleep(0.3)
            try:
                k = kind(c)
            except Exception:
                seen.discard(c)
                continue
            s = secs(c)
            if k == 'menu' and s >= 200:
                result = 'good'
                log(f'{name}: main menu at {s} s ({os.path.basename(c)})')
                break
            if s < 230:
                continue
            if k == 'title':
                titles += 1
                others = 0
                send('0:START@30r')
                time.sleep(2)
                send('0:START@30r')
            elif titles:
                others += 1
                if others >= 2 and titles >= 6:
                    result = 'bad'
                    log(f'{name}: {titles} title captures with START sent, no main menu (back to the attract '
                        f'loop at {s} s)')
                    break
                if others >= 2:
                    send('0:A@3r')
            if s > 440:
                result = 'bad' if titles >= 3 else 'inconclusive'
                log(f'{name}: {s} s, {titles} title captures with START, no main menu')
                break
    if p.poll() is None:
        subprocess.run(['powershell', '-NoProfile', '-Command', f'Stop-Process -Id {pid} -Force'], capture_output=True)
    rest = p.stdout.read()
    p.wait()
    if 'put back' not in rest:
        log(f'{name}: WARNING the run script did not report the toml put back: {rest[-400:]}')
    if result is None:
        result = 'inconclusive'
        log(f'{name}: Ryujinx ended by itself, {titles} title captures')
    try:
        os.replace(LIVE, f'{ROOT}/out/emu_runs/{name}/live_input.txt')
    except OSError:
        pass
    open(LIVE, 'w').close()
    hot = ''
    for lp in glob.glob(f'{ROOT}/out/emu_runs/{name}/logs/**/*.log', recursive=True):
        for l in open(lp, encoding='utf-8', errors='replace'):
            if 'bulk copies' in l:
                hot = re.search(r'bulk copies.*?on;', l).group(0) if re.search(r'bulk copies.*?on;', l) else hot
    log(f'{name}: {result} ({len(on)} on; {hot})')
    return result


def main():
    first = int(sys.argv[sys.argv.index('--first-name') + 1]) if '--first-name' in sys.argv else 41
    all_copies = [m.group(1) for m in (re.match(r'([0-9A-F]{8}) ', l) for l in
                  open(ROOT + '/app/src/cpu/hot/localized_bulk.txt', encoding='utf-8')) if m]
    if os.path.isfile(STATE):
        st = open(STATE, encoding='utf-8').read().split()
        n, cand = int(st[0]), st[1:]
        log(f'resumed: {len(cand)} candidates, next run nx{n}')
    else:
        n, cand = first, list(all_copies)
        log(f'start: {len(cand)} candidates')
    retries = 0
    while len(cand) > 1:
        half = cand[:len(cand) // 2]
        name = f'nx{n}'
        n += 1
        r = run_step(name, set(half), all_copies)
        if r == 'bad':
            cand = half
        elif r == 'good':
            cand = cand[len(cand) // 2:]
        else:
            retries += 1
            if retries > 2:
                log('three inconclusive runs in a row: stopping')
                break
            continue
        retries = 0
        with open(STATE, 'w', encoding='utf-8') as f:
            f.write(f'{n} ' + ' '.join(cand))
        log(f'{len(cand)} candidates left: {" ".join(cand[:12])}{" ..." if len(cand) > 12 else ""}')
    if len(cand) == 1:
        log(f'one left: sub_{cand[0]}; confirming it alone')
        r = run_step(f'nx{n}', {cand[0]}, all_copies)
        log(f'sub_{cand[0]} alone on: {r} ({"it is the culprit" if r == "bad" else "NOT alone: an interaction"})')


main()
