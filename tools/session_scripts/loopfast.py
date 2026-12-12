"""Sample one NCAA GameKernel::Loop (global address) every ~0.5 ms; print each change of its update fields.

python loopfast.py GLOBAL_HEX SECONDS [DELAY_S]
Fields: +40 pause count, +88 elapsed ns, +96 debt ns, +104 dt ns, +112 ticks, +116 dt float, +160 last (-now), +168.
"""
import ctypes
import struct
import sys
import time

sys.path.insert(0, 'D:/ncaa14/tmp/claude/8ec81d623034f044/cd053bf8-0882-4a3c-95be-b6f8d9678058/scratchpad')
import loops as L  # noqa: E402

ctypes.windll.winmm.timeBeginPeriod(1)


def main():
    g, seconds = int(sys.argv[1], 16), float(sys.argv[2])
    time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 0)
    pid = (L.P.find_pid('renut.exe') or [None])[0]
    h = L.k32.OpenProcess(0x0410, False, pid)
    obj = struct.unpack('>I', L.rd(h, g, 4))[0]
    t0 = time.perf_counter()
    last = None
    rows = 0
    pauses = 0
    samples = 0
    while time.perf_counter() - t0 < seconds:
        raw = L.rd(h, obj, 184)
        samples += 1
        s64 = lambda o: struct.unpack_from('>q', raw, o)[0]
        cur = (struct.unpack_from('>I', raw, 40)[0], struct.unpack_from('>I', raw, 112)[0], s64(104),
               struct.unpack_from('>f', raw, 116)[0], s64(96), s64(168))
        if cur[0]:
            pauses += 1
        if last is None or cur[1] != last[1] or cur[0] != last[0]:
            print('%8.2f ms  pause %d ticks %d dt %.3f ms (f %.3f) debt %.3f p168 %.3f elapsed %.3f' % (
                (time.perf_counter() - t0) * 1000, cur[0], cur[1], cur[2] / 1e6, cur[3] * 1000, cur[4] / 1e6,
                cur[5] / 1e6, s64(88) / 1e6), flush=True)
            rows += 1
        last = cur
        time.sleep(0.0003)
    print('samples', samples, 'paused in', pauses)


if __name__ == '__main__':
    main()
