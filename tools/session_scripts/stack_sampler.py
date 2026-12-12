"""Inclusive stack sampling of chosen renut.exe threads (by thread description), symbols loaded once.

python stack_sampler.py OUT SECONDS INTERVAL_MS "F8000178,F8000174,..." [--frames 48]
Writes OUT with, per thread: samples, the functions by inclusive share (anywhere on the stack), and the top chains.
"""
import collections
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

sys.path.insert(0, 'D:/ncaa14/ncaa14-nx/tools')
import pc_thread_stacks as P  # noqa: E402

k32 = P.k32
dbg = P.dbg
k32.GetThreadDescription.argtypes = [wt.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]


def describe(ht):
    p = ctypes.c_wchar_p()
    if k32.GetThreadDescription(ht, ctypes.byref(p)) >= 0 and p.value:
        return p.value
    return ''


def main():
    out, seconds, interval = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]) / 1000.0
    wanted = [w for w in sys.argv[4].split(',') if w]
    depth = 48
    pid = (P.find_pid('renut.exe') or [None])[0]
    if not pid:
        sys.exit('no renut.exe')
    hproc = k32.OpenProcess(P.PROCESS_ALL_ACCESS, False, pid)
    dbg.SymSetOptions(0x2 | 0x200)
    dbg.SymInitializeW(hproc, None, True)
    fta = P.FTA(dbg.SymFunctionTableAccess64)
    gmb = P.GMB(dbg.SymGetModuleBase64)
    raw = ctypes.create_string_buffer(1232 + 16)
    base = (ctypes.addressof(raw) + 15) & ~15
    # Pick the threads once.
    chosen = {}
    for tid in P.threads(pid):
        ht = k32.OpenThread(P.THREAD_ALL_ACCESS, False, tid)
        if not ht:
            continue
        name = describe(ht)
        if any(w in name for w in wanted):
            chosen[tid] = (ht, name)
        else:
            k32.CloseHandle(ht)
    print('threads:', [n for _, n in chosen.values()])
    names = {}
    incl = collections.defaultdict(collections.Counter)
    leaf = collections.defaultdict(collections.Counter)
    chains = collections.defaultdict(collections.Counter)
    count = collections.Counter()
    end = time.time() + seconds
    while time.time() < end:
        for tid, (ht, name) in chosen.items():
            k32.SuspendThread(ht)
            pcs = []
            try:
                ctypes.memset(base, 0, 1232)
                ctypes.c_uint32.from_address(base + 0x30).value = P.CONTEXT_FULL
                if not k32.GetThreadContext(ht, ctypes.c_void_p(base)):
                    continue
                sf = P.STACKFRAME64()
                sf.AddrPC.Offset, sf.AddrPC.Mode = ctypes.c_uint64.from_address(base + 0xF8).value, 3
                sf.AddrStack.Offset, sf.AddrStack.Mode = ctypes.c_uint64.from_address(base + 0x98).value, 3
                sf.AddrFrame.Offset, sf.AddrFrame.Mode = ctypes.c_uint64.from_address(base + 0xA0).value, 3
                for _ in range(depth):
                    if not dbg.StackWalk64(P.MACHINE_AMD64, hproc, ht, ctypes.byref(sf), ctypes.c_void_p(base), None,
                                           fta, gmb, None):
                        break
                    if not sf.AddrPC.Offset:
                        break
                    pcs.append(sf.AddrPC.Offset)
            finally:
                k32.ResumeThread(ht)
            fn = []
            for pc in pcs:
                if pc not in names:
                    n = P.name_of(hproc, pc)
                    names[pc] = n.split(' ')[0].split('+')[0]
                fn.append(names[pc])
            count[name] += 1
            for f in set(fn):
                incl[name][f] += 1
            if fn:
                leaf[name][fn[0]] += 1
            chains[name][' <- '.join(fn[:10])] += 1
        time.sleep(interval)
    with open(out, 'w') as f:
        for name in sorted(count, key=lambda n: -count[n]):
            n = count[name]
            f.write('== %s: %d samples\n' % (name, n))
            f.write('  inclusive:\n')
            for fnc, c in incl[name].most_common(60):
                f.write('    %5.1f%%  %s\n' % (100.0 * c / n, fnc))
            f.write('  leaf:\n')
            for fnc, c in leaf[name].most_common(20):
                f.write('    %5.1f%%  %s\n' % (100.0 * c / n, fnc))
            f.write('  chains:\n')
            for ch, c in chains[name].most_common(15):
                f.write('    %5.1f%%  %s\n' % (100.0 * c / n, ch))
    print('wrote', out, dict(count))


if __name__ == '__main__':
    main()
