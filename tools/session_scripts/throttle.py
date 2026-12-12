"""Throttle one renut.exe thread (by description) by suspending it part of each period.

python throttle.py NAME OFF_MS PERIOD_MS SECONDS [DELAY_S]
The thread gets (PERIOD-OFF)/PERIOD of the wall time. Logs start and stop times.
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

sys.path.insert(0, 'D:/ncaa14/ncaa14-nx/tools')
import pc_thread_stacks as P  # noqa: E402

k32 = P.k32
k32.GetThreadDescription.argtypes = [wt.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
ctypes.windll.winmm.timeBeginPeriod(1)


def main():
    name, off, period, seconds = sys.argv[1], float(sys.argv[2]) / 1000, float(sys.argv[3]) / 1000, float(sys.argv[4])
    delay = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
    time.sleep(delay)
    pid = (P.find_pid('renut.exe') or [None])[0]
    if not pid:
        sys.exit('no renut.exe')
    target = None
    for tid in P.threads(pid):
        ht = k32.OpenThread(P.THREAD_ALL_ACCESS, False, tid)
        if not ht:
            continue
        p = ctypes.c_wchar_p()
        if k32.GetThreadDescription(ht, ctypes.byref(p)) >= 0 and p.value and name in p.value:
            target = (ht, p.value)
            break
        k32.CloseHandle(ht)
    if not target:
        sys.exit('no thread ' + name)
    ht, desc = target
    print('throttling', desc, 'from', time.strftime('%H:%M:%S'), flush=True)
    end = time.time() + seconds
    cycles = 0
    while time.time() < end:
        k32.SuspendThread(ht)
        time.sleep(off)
        k32.ResumeThread(ht)
        time.sleep(period - off)
        cycles += 1
    print('stopped', time.strftime('%H:%M:%S'), cycles, 'cycles', flush=True)


if __name__ == '__main__':
    main()
