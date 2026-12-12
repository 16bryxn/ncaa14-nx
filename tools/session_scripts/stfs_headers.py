"""Prints each Xbox 360 package's header fields (as renut_engine/dlc_install.cpp reads them) under a folder, and
compares archive headers. Reads only; never runs anything from the folder.
Usage: python -I stfs_headers.py DLC_FOLDER [STOCK_GAME MOD_FILES]"""
import os
import struct
import sys


def be32(b, o):
    return struct.unpack(">I", b[o:o + 4])[0]


def name_at(b, o, chars=64):
    s = []
    for i in range(chars):
        ch = struct.unpack(">H", b[o + 2 * i:o + 2 * i + 2])[0]
        if ch == 0:
            break
        s.append(chr(ch) if ch < 0x80 else "?")
    return "".join(s)


root = sys.argv[1]
for dirpath, _, files in sorted(os.walk(root)):
    for f in sorted(files):
        p = os.path.join(dirpath, f)
        with open(p, "rb") as fh:
            h = fh.read(0x500)
        magic = h[:4].decode("latin-1")
        rel = os.path.relpath(p, root)
        if magic not in ("LIVE", "PIRS", "CON "):
            print(f"{rel}: not a package (magic {h[:4]!r})")
            continue
        print(f"{rel}: {magic.strip()}, content type {be32(h, 0x344):X}, title {be32(h, 0x360):08X}, "
              f"{os.path.getsize(p) / 1e6:.1f} MB, '{name_at(h, 0x411)}'")

if len(sys.argv) > 3:
    stock, mod = sys.argv[2], sys.argv[3]
    for f in sorted(os.listdir(mod)):
        if not f.lower().endswith(".ast"):
            continue
        sp = next((os.path.join(stock, s) for s in os.listdir(stock) if s.lower() == f.lower()), None)
        with open(os.path.join(mod, f), "rb") as fh:
            mh = fh.read(32)
        line = f"{f}: mod {os.path.getsize(os.path.join(mod, f)) / 1e6:.1f} MB, header {mh[:16].hex()}"
        if sp:
            with open(sp, "rb") as fh:
                sh = fh.read(32)
            line += f"; stock {os.path.getsize(sp) / 1e6:.1f} MB, header {sh[:16].hex()} ({'same' if sh[:8] == mh[:8] else 'DIFFERENT'} first 8 bytes)"
        print(line)
