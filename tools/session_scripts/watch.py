"""Hardware write watch on a guest address in the running renut.exe (PC, guest base 1<<36); prints the writers.

python watch.py GLOBAL_HEX OFFSET_HEX SECONDS [DELAY_S]
GLOBAL_HEX holds a guest pointer (the loop object); the watch is on *GLOBAL + OFFSET (4 bytes). The process is
attached as a debugger (not killed on detach); every other exception is passed on to the game unhandled.
"""
import collections
import ctypes
import ctypes.wintypes as wt
import struct
import sys
import time

sys.path.insert(0, 'D:/ncaa14/tmp/claude/8ec81d623034f044/cd053bf8-0882-4a3c-95be-b6f8d9678058/scratchpad')
import loops as L  # noqa: E402

P = L.P
k32 = ctypes.windll.kernel32
dbg = P.dbg


class EXCEPTION_RECORD(ctypes.Structure):
    _fields_ = [('ExceptionCode', wt.DWORD), ('ExceptionFlags', wt.DWORD), ('ExceptionRecord', ctypes.c_void_p),
                ('ExceptionAddress', ctypes.c_void_p), ('NumberParameters', wt.DWORD),
                ('ExceptionInformation', ctypes.c_uint64 * 15)]


class DEBUG_EVENT(ctypes.Structure):
    _fields_ = [('dwDebugEventCode', wt.DWORD), ('dwProcessId', wt.DWORD), ('dwThreadId', wt.DWORD),
                ('pad', wt.DWORD), ('u', ctypes.c_byte * 160)]


EXCEPTION_DEBUG_EVENT, CREATE_THREAD_DEBUG_EVENT, EXIT_PROCESS_DEBUG_EVENT = 1, 2, 5
DBG_CONTINUE, DBG_EXCEPTION_NOT_HANDLED = 0x00010002, 0x80010001
STATUS_SINGLE_STEP, STATUS_BREAKPOINT = 0x80000004, 0x80000003
CONTEXT_DEBUG_REGISTERS = 0x00100010
k32.WaitForDebugEvent.argtypes = [ctypes.POINTER(DEBUG_EVENT), wt.DWORD]
k32.ContinueDebugEvent.argtypes = [wt.DWORD, wt.DWORD, wt.DWORD]


def set_dr(tid, addr, on):
    ht = k32.OpenThread(P.THREAD_ALL_ACCESS, False, tid)
    if not ht:
        return False
    raw = ctypes.create_string_buffer(1232 + 16)
    base = (ctypes.addressof(raw) + 15) & ~15
    ctypes.c_uint32.from_address(base + 0x30).value = CONTEXT_DEBUG_REGISTERS
    ok = k32.GetThreadContext(ht, ctypes.c_void_p(base))
    if ok:
        ctypes.c_uint64.from_address(base + 0x48).value = addr if on else 0  # Dr0
        # Dr7: L0, RW0 = 01 (write), LEN0 = 11 (4 bytes)
        ctypes.c_uint64.from_address(base + 0x70).value = (1 | (1 << 16) | (3 << 18)) if on else 0
        ctypes.c_uint32.from_address(base + 0x30).value = CONTEXT_DEBUG_REGISTERS
        ok = k32.SetThreadContext(ht, ctypes.c_void_p(base))
    k32.CloseHandle(ht)
    return bool(ok)


def main():
    g, off, seconds = int(sys.argv[1], 16), int(sys.argv[2], 16), float(sys.argv[3])
    time.sleep(float(sys.argv[4]) if len(sys.argv) > 4 else 0)
    pid = (P.find_pid('renut.exe') or [None])[0]
    hproc = k32.OpenProcess(P.PROCESS_ALL_ACCESS, False, pid)
    obj = struct.unpack('>I', L.rd(hproc, g, 4))[0]
    addr = L.BASE + obj + off
    print('watching guest %08X (host %X)' % (obj + off, addr), flush=True)
    dbg.SymSetOptions(0x2 | 0x200)
    dbg.SymInitializeW(hproc, None, True)
    if not k32.DebugActiveProcess(pid):
        sys.exit('DebugActiveProcess failed %d' % k32.GetLastError())
    k32.DebugSetProcessKillOnExit(False)
    hits = collections.Counter()
    values = collections.Counter()
    threads = set()
    end = time.time() + seconds
    armed = False
    ev = DEBUG_EVENT()
    while time.time() < end:
        if not k32.WaitForDebugEvent(ctypes.byref(ev), 200):
            if not armed:
                for tid in P.threads(pid):
                    if set_dr(tid, addr, True):
                        threads.add(tid)
                armed = True
                print('armed on', len(threads), 'threads', flush=True)
            continue
        status = DBG_CONTINUE
        if ev.dwDebugEventCode == EXCEPTION_DEBUG_EVENT:
            rec = EXCEPTION_RECORD.from_buffer_copy(bytes(ev.u)[:ctypes.sizeof(EXCEPTION_RECORD)])
            if rec.ExceptionCode == STATUS_SINGLE_STEP:
                pc = rec.ExceptionAddress or 0
                hits[(ev.dwThreadId, P.name_of(hproc, pc).split(' ')[0])] += 1
                v = L.rd(hproc, obj + off, 4)
                values[round(struct.unpack('>f', v)[0] * 1000, 3)] += 1
            elif rec.ExceptionCode == STATUS_BREAKPOINT and not armed:
                status = DBG_CONTINUE  # the attach breakpoint
            else:
                status = DBG_EXCEPTION_NOT_HANDLED
        elif ev.dwDebugEventCode == CREATE_THREAD_DEBUG_EVENT and armed:
            set_dr(ev.dwThreadId, addr, True)
        elif ev.dwDebugEventCode == EXIT_PROCESS_DEBUG_EVENT:
            k32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, DBG_CONTINUE)
            break
        k32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, status)
    for tid in P.threads(pid):
        set_dr(tid, addr, False)
    k32.DebugActiveProcessStop(pid)
    print('writers:')
    for (tid, name), n in hits.most_common(20):
        print('  %6d  tid %d  %s' % (n, tid, name))
    print('values (ms):', values.most_common(10))


if __name__ == '__main__':
    main()
