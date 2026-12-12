"""Can dbghelp read renut.pdb offline? python symtest.py EXE [RVA ...]"""
import ctypes
import ctypes.wintypes as wt
import sys

dbg = ctypes.WinDLL('dbghelp', use_last_error=True)
dbg.SymInitializeW.argtypes = [wt.HANDLE, wt.LPCWSTR, wt.BOOL]
dbg.SymLoadModuleExW.restype = ctypes.c_uint64
dbg.SymLoadModuleExW.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR, ctypes.c_uint64, wt.DWORD,
                                 ctypes.c_void_p, wt.DWORD]


class SYMBOL_INFO(ctypes.Structure):
    _fields_ = [('SizeOfStruct', wt.ULONG), ('TypeIndex', wt.ULONG), ('Reserved', ctypes.c_uint64 * 2),
                ('Index', wt.ULONG), ('Size', wt.ULONG), ('ModBase', ctypes.c_uint64), ('Flags', wt.ULONG),
                ('Value', ctypes.c_uint64), ('Address', ctypes.c_uint64), ('Register', wt.ULONG),
                ('Scope', wt.ULONG), ('Tag', wt.ULONG), ('NameLen', wt.ULONG), ('MaxNameLen', wt.ULONG),
                ('Name', ctypes.c_char * 512)]


h = wt.HANDLE(0x1234)
dbg.SymSetOptions(0x2 | 0x200)
print('init', dbg.SymInitializeW(h, None, False))
base = 0x140000000
b = dbg.SymLoadModuleExW(h, None, sys.argv[1], None, base, 0, None, 0)
print('load', hex(b), ctypes.get_last_error())
for a in sys.argv[2:]:
    sym = SYMBOL_INFO()
    sym.SizeOfStruct = 88
    sym.MaxNameLen = 500
    disp = ctypes.c_uint64(0)
    ok = dbg.SymFromAddr(h, ctypes.c_uint64(base + int(a, 16)), ctypes.byref(disp), ctypes.byref(sym))
    print(a, ok, sym.Name.decode(errors='replace') if ok else ctypes.get_last_error(), hex(disp.value))
