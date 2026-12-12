"""Read NCAA's four GameKernel::Loop objects (globals 83E48430..3C) from the running renut.exe (PC, guest base 1<<36).

python loops.py SECONDS INTERVAL_S [DELAY_S]
Per loop: vtable, mode (+44), hz (+52), period ns (+64), max (+80), pause count (+40), paused ns (+168),
dt s (+116), ticks (+112), the stats (+144 ns, +152 float).
"""
import ctypes
import ctypes.wintypes as wt
import struct
import sys
import time

sys.path.insert(0, 'D:/ncaa14/ncaa14-nx/tools')
import pc_thread_stacks as P  # noqa: E402

k32 = ctypes.windll.kernel32
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                  ctypes.POINTER(ctypes.c_size_t)]
BASE = 1 << 36
GLOBALS = [0x83E48430, 0x83E48434, 0x83E48438, 0x83E4843C]


def rd(h, va, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(BASE + va), buf, n, ctypes.byref(got)):
        return None
    return buf.raw


def main():
    seconds, interval = float(sys.argv[1]), float(sys.argv[2])
    time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 0)
    pid = (P.find_pid('renut.exe') or [None])[0]
    if not pid:
        sys.exit('no renut.exe')
    h = k32.OpenProcess(0x0410, False, pid)
    end = time.time() + seconds
    prev = {}
    t0 = time.time()
    while time.time() < end:
        now = time.time()
        line = []
        for g in GLOBALS:
            p = rd(h, g, 4)
            if not p:
                line.append('%08X: ?' % g)
                continue
            obj = struct.unpack('>I', p)[0]
            raw = rd(h, obj, 184) if obj else None
            if not raw:
                line.append('%08X: obj %08X ?' % (g, obj))
                continue
            u32 = lambda o: struct.unpack_from('>I', raw, o)[0]
            s64 = lambda o: struct.unpack_from('>q', raw, o)[0]
            f32 = lambda o: struct.unpack_from('>f', raw, o)[0]
            ticks = u32(112)
            rate = ''
            if g in prev:
                pt, pticks = prev[g]
                rate = ' %.1f/s' % ((ticks - pticks) / (now - pt))
            prev[g] = (now, ticks)
            line.append('%08X vt %08X mode %d hz %.2f per %.2fms max %.2fms pause %d/%.1fms dt %.2fms ticks %d%s '
                        'debt %.2fms st %.2fms/%.2f' % (
                            obj, u32(0), u32(44), f32(52), s64(64) / 1e6, s64(80) / 1e6, u32(40),
                            s64(168) / 1e6, f32(116) * 1000, ticks, rate, s64(96) / 1e6, s64(144) / 1e6,
                            f32(152)))
        print('%6.1f s  ' % (now - t0) + '\n          '.join(line), flush=True)
        time.sleep(interval)


if __name__ == '__main__':
    main()
