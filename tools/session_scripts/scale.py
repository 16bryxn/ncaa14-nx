"""The render loop's (global 83E48434) frame scale (+392), latched dt (+396), latch flag (+400), dt (+116), ticks.

python scale.py SECONDS INTERVAL_S [DELAY_S]
"""
import struct
import sys
import time

sys.path.insert(0, 'D:/ncaa14/tmp/claude/8ec81d623034f044/cd053bf8-0882-4a3c-95be-b6f8d9678058/scratchpad')
import loops as L  # noqa: E402


def main():
    seconds, interval = float(sys.argv[1]), float(sys.argv[2])
    time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 0)
    pid = (L.P.find_pid('renut.exe') or [None])[0]
    h = L.k32.OpenProcess(0x0410, False, pid)
    t0 = time.time()
    prev = None
    while time.time() - t0 < seconds:
        obj = struct.unpack('>I', L.rd(h, 0x83E48434, 4))[0]
        raw = L.rd(h, obj, 420)
        ticks = struct.unpack_from('>I', raw, 112)[0]
        now = time.time()
        rate = (ticks - prev[1]) / (now - prev[0]) if prev else 0
        prev = (now, ticks)
        print('%6.1f s scale %.4f latched %.3f ms flag %d dt %.3f ms int dt %.3f ms ticks/s %.1f' % (
            now - t0, struct.unpack_from('>f', raw, 392)[0], struct.unpack_from('>f', raw, 396)[0] * 1000,
            raw[400], struct.unpack_from('>f', raw, 116)[0] * 1000, struct.unpack_from('>q', raw, 104)[0] / 1e6,
            rate), flush=True)
        time.sleep(interval)


if __name__ == '__main__':
    main()
