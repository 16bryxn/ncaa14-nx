"""Write a big-endian u32 into a guest object of the running renut.exe (PC, guest base 1<<36).

python setword.py GLOBAL_HEX OFFSET_HEX VALUE [DELAY_S]
GLOBAL_HEX holds the object's guest pointer; *GLOBAL + OFFSET gets VALUE (decimal). Prints the old value.
"""
import ctypes
import struct
import sys
import time

sys.path.insert(0, 'D:/ncaa14/tmp/claude/8ec81d623034f044/cd053bf8-0882-4a3c-95be-b6f8d9678058/scratchpad')
import loops as L  # noqa: E402

g, off, value = int(sys.argv[1], 16), int(sys.argv[2], 16), int(sys.argv[3])
time.sleep(float(sys.argv[4]) if len(sys.argv) > 4 else 0)
pid = (L.P.find_pid('renut.exe') or [None])[0]
h = L.k32.OpenProcess(0x0438, False, pid)
obj = struct.unpack('>I', L.rd(h, g, 4))[0]
old = struct.unpack('>I', L.rd(h, obj + off, 4))[0]
buf = struct.pack('>I', value)
ok = L.k32.WriteProcessMemory(h, ctypes.c_void_p(L.BASE + obj + off), buf, 4, None)
print('%s %08X+%X: %d -> %d (%s)' % (time.strftime('%H:%M:%S'), obj, off, old, value, 'ok' if ok else 'failed'))
