"""Restrict renut.exe to a core mask for a while, then restore it.

python affinity.py MASK_HEX SECONDS [DELAY_S]
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

sys.path.insert(0, 'D:/ncaa14/ncaa14-nx/tools')
import pc_thread_stacks as P  # noqa: E402

k32 = P.k32
k32.GetProcessAffinityMask.argtypes = [wt.HANDLE, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
k32.SetProcessAffinityMask.argtypes = [wt.HANDLE, ctypes.c_size_t]


def main():
    mask, seconds = int(sys.argv[1], 16), float(sys.argv[2])
    time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
    pid = (P.find_pid('renut.exe') or [None])[0]
    if not pid:
        sys.exit('no renut.exe')
    h = k32.OpenProcess(0x0200 | 0x0400, False, pid)  # SET_INFORMATION | QUERY_INFORMATION
    old, sysm = ctypes.c_size_t(), ctypes.c_size_t()
    k32.GetProcessAffinityMask(h, ctypes.byref(old), ctypes.byref(sysm))
    print('mask was %X (system %X); setting %X at %s' % (old.value, sysm.value, mask, time.strftime('%H:%M:%S')),
          flush=True)
    print('set', k32.SetProcessAffinityMask(h, mask), flush=True)
    time.sleep(seconds)
    k32.SetProcessAffinityMask(h, old.value)
    print('restored at', time.strftime('%H:%M:%S'), flush=True)


if __name__ == '__main__':
    main()
