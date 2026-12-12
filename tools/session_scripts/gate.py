"""Read NCAA's loop gate (83E488EC: +0 the render loop's "go" for the 30 Hz loop, +4 the 30 Hz loop's for the render
loop, +12 the sync flag) from the running renut.exe a few times.  python gate.py [N]"""
import struct
import sys
import time

sys.path.insert(0, 'D:/ncaa14/tmp/claude/8ec81d623034f044/cd053bf8-0882-4a3c-95be-b6f8d9678058/scratchpad')
import loops as L  # noqa: E402
L.BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else L.BASE

pid = (L.P.find_pid('renut.exe') or [None])[0]
if not pid:
    sys.exit('no renut.exe')
h = L.k32.OpenProcess(0x0410, False, pid)
for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 10):
    b = L.rd(h, 0x83E488EC, 16)
    print(' '.join('%08X' % v for v in struct.unpack('>4I', b)), 'flag', b[12])
    time.sleep(0.2)
