"""Throttle the renut.exe thread whose stack holds a given function (sampled a few times), or by description.

python throttle_fn.py FUNC_OR_NAME OFF_MS PERIOD_MS SECONDS [DELAY_S]
FUNC_OR_NAME: "fn:sub_82BE6E90" picks the thread seen most often with that function on its stack.
"""
import collections
import ctypes
import ctypes.wintypes as wt
import sys
import time

sys.path.insert(0, 'D:/ncaa14/ncaa14-nx/tools')
import pc_thread_stacks as P  # noqa: E402

k32 = P.k32
dbg = P.dbg
k32.GetThreadDescription.argtypes = [wt.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
ctypes.windll.winmm.timeBeginPeriod(1)


def describe(ht):
    p = ctypes.c_wchar_p()
    if k32.GetThreadDescription(ht, ctypes.byref(p)) >= 0 and p.value:
        return p.value
    return ''


def stack_names(hproc, ht, fta, gmb, base, names):
    k32.SuspendThread(ht)
    pcs = []
    try:
        ctypes.memset(base, 0, 1232)
        ctypes.c_uint32.from_address(base + 0x30).value = P.CONTEXT_FULL
        if not k32.GetThreadContext(ht, ctypes.c_void_p(base)):
            return []
        sf = P.STACKFRAME64()
        sf.AddrPC.Offset, sf.AddrPC.Mode = ctypes.c_uint64.from_address(base + 0xF8).value, 3
        sf.AddrStack.Offset, sf.AddrStack.Mode = ctypes.c_uint64.from_address(base + 0x98).value, 3
        sf.AddrFrame.Offset, sf.AddrFrame.Mode = ctypes.c_uint64.from_address(base + 0xA0).value, 3
        for _ in range(48):
            if not dbg.StackWalk64(P.MACHINE_AMD64, hproc, ht, ctypes.byref(sf), ctypes.c_void_p(base), None, fta, gmb,
                                   None):
                break
            if not sf.AddrPC.Offset:
                break
            pcs.append(sf.AddrPC.Offset)
    finally:
        k32.ResumeThread(ht)
    out = []
    for pc in pcs:
        if pc not in names:
            names[pc] = P.name_of(hproc, pc).split(' ')[0].split('+')[0]
        out.append(names[pc])
    return out


def main():
    what, off, period, seconds = sys.argv[1], float(sys.argv[2]) / 1000, float(sys.argv[3]) / 1000, float(sys.argv[4])
    delay = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
    time.sleep(delay)
    pid = (P.find_pid('renut.exe') or [None])[0]
    if not pid:
        sys.exit('no renut.exe')
    handles = {}
    for tid in P.threads(pid):
        ht = k32.OpenThread(P.THREAD_ALL_ACCESS, False, tid)
        if ht:
            handles[tid] = (ht, describe(ht))
    target = None
    print('threads:', sorted(collections.Counter(d for _, d in handles.values()).items()), flush=True)
    if what.startswith('fn:'):
        fn = what[3:]
        hproc = k32.OpenProcess(P.PROCESS_ALL_ACCESS, False, pid)
        dbg.SymSetOptions(0x2 | 0x200)
        dbg.SymInitializeW(hproc, None, True)
        fta = P.FTA(dbg.SymFunctionTableAccess64)
        gmb = P.GMB(dbg.SymGetModuleBase64)
        raw = ctypes.create_string_buffer(1232 + 16)
        base = (ctypes.addressof(raw) + 15) & ~15
        names = {}
        hits = collections.Counter()
        game = {t: v for t, v in handles.items() if v[1].startswith('XT@')}
        for _ in range(40):
            for tid, (ht, desc) in game.items():
                if any(fn in n for n in stack_names(hproc, ht, fta, gmb, base, names)):
                    hits[tid] += 1
            time.sleep(0.01)
        print('hits', [(handles[t][1], c) for t, c in hits.most_common(4)], flush=True)
        if hits:
            target = handles[hits.most_common(1)[0][0]]
    else:
        wants = what.split('|')
        target = [(ht, desc) for tid, (ht, desc) in handles.items() if any(w in desc for w in wants)]
        if len(target) != len(wants):
            sys.exit('want %d threads, found %s' % (len(wants), [d for _, d in target]))
    if not target:
        sys.exit('no thread ' + what)
    if not isinstance(target, list):
        target = [target]
    print('throttling', [d for _, d in target], 'from', time.strftime('%H:%M:%S'), flush=True)
    end = time.time() + seconds
    cycles = 0
    while time.time() < end:
        for ht, _ in target:
            k32.SuspendThread(ht)
        time.sleep(off)
        for ht, _ in target:
            k32.ResumeThread(ht)
        time.sleep(period - off)
        cycles += 1
    print('stopped', time.strftime('%H:%M:%S'), cycles, 'cycles', flush=True)


if __name__ == '__main__':
    main()
