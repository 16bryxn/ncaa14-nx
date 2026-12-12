"""Checks a linked Switch ELF: no linker veneer anywhere on the fault/resume path.

A veneer (adrp x16 / add x16 / br x16) is what the linker puts in front of a b/bl whose target is past its
128 MB reach. On the fault/resume path that clobbers x16 while it still holds the faulting code's value:
- Console run5 (build 30): the exception entry's `bl svcReturnFromException` went through one, so every resumed
  fault came back with x16 clobbered (findings 27).
- Console runs 8-9 (builds 37-39): crt0's `b __libnx_exception_entry` (the kernel enters at _start for every fault)
  went through one before the entry saved anything, so the dump held x16 = the entry's address, and the resume
  handed it back: a texture copy's byte counter in x16 ran 3.7 MB into uncommitted guest memory at every start of
  run 9 (findings 34). The fix put the entry in .crt0 (exception_handler_switch.cpp).

The path, in order, and the rule for each step:
  1. The kernel -> _start. Horizon has no EL0 vector table: a user exception enters the module at its start, crt0's
     _start, with x0/x1 set; crt0 dispatches on them. _start must be the start of the text (address 0).
  2. crt0 -> __libnx_exception_entry: a direct b (its label the entry itself, never a veneer), within 128 MB.
  3. __libnx_exception_entry (until the dump is written, and its svcReturnFromException): no b/bl/br leaving it.
  4. RexExceptionReturnEntry (entered by the kernel's return, the registers already in the dump): only the bl to
     __libnx_exception_handler, which may be a veneer (x16 is free there).
  5. RexResumeFromException (loads x0-x29 from the dump, then traps at RexResumeTrap into step 1): no b/bl/br
     leaving it. Its callers are C (x16 is free before it loads the dump), so a veneer *into* it is allowed.
  6. No veneer may lead into __libnx_exception_entry or RexExceptionReturnEntry from anywhere in the image, and none
     into RexResumeTrap (a trap address, never a branch target).
Usage: check_exc_veneers.py <elf> [objdump]
Exit 0 = clean, 1 = a forbidden branch or veneer, 2 = a symbol is missing.
"""
import re
import subprocess
import sys

STRICT = ("__libnx_exception_entry", "RexResumeFromException")
ALLOWED = {"RexExceptionReturnEntry": ("__libnx_exception_handler", "____libnx_exception_handler_veneer")}
NO_VENEER_INTO = ("__libnx_exception_entry", "RexExceptionReturnEntry", "RexResumeTrap")
REACH = 128 << 20
CRT0_SPAN = 0x200  # crt0's dispatch (libnx 4.x: the exception branch at _start+0x8c)

BRANCH = re.compile(r"\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(b|bl|br|blr)(?:\.\w+)?\s+(\S+)(?:\s+<([^>]+)>)?")


def disasm(objdump, elf, start, stop):
    return subprocess.run([objdump, "-d", f"--start-address={start:#x}", f"--stop-address={stop:#x}", elf],
                          capture_output=True, text=True, check=True).stdout.splitlines()


def main():
    elf = sys.argv[1]
    objdump = sys.argv[2] if len(sys.argv) > 2 else "aarch64-none-elf-objdump"
    nm = objdump.replace("objdump", "nm")
    wanted = set(STRICT) | set(ALLOWED) | {"_start", "RexResumeTrap"}
    allowed_names = {n for targets in ALLOWED.values() for n in targets}
    syms, veneers, addr_of = {}, [], {}
    for line in subprocess.run([nm, "-S", elf], capture_output=True, text=True, check=True).stdout.splitlines():
        p = line.split()
        name = p[-1]
        if len(p) == 4 and name in wanted:
            syms[name] = (int(p[0], 16), int(p[1], 16))
        elif len(p) == 3 and name in wanted:  # no size (RexResumeTrap, a label)
            syms[name] = (int(p[0], 16), 0)
        if name.endswith("_veneer"):
            veneers.append(name)
        if name in allowed_names and len(p) >= 3:
            addr_of[name] = int(p[0], 16)
    for name in sorted(wanted):
        if name not in syms:
            print(f"check_exc_veneers: {name} not found in {elf}")
            return 2
    bad = 0

    # Step 6: no veneer into the entry, the return entry or the trap, from anywhere.
    for v in veneers:
        target = v.strip("_")[: -len("veneer")].rstrip("_")
        if any(target == n.strip("_") for n in NO_VENEER_INTO):
            print(f"check_exc_veneers: a veneer leads into the fault path: {v}")
            bad += 1

    # Step 1: _start is the text's start.
    start = syms["_start"][0]
    if start != 0:
        print(f"check_exc_veneers: _start at {start:#x}, not at the module's start")
        bad += 1

    # Step 2: crt0's branch to the entry is direct and within reach.
    entry = syms["__libnx_exception_entry"][0]
    direct = False
    for line in disasm(objdump, elf, start, start + CRT0_SPAN):
        m = BRANCH.match(line)
        if not m or m.group(2) in ("br", "blr"):
            continue
        target = int(m.group(3), 16)
        label = (m.group(4) or "").split("+")[0]
        if target == entry:
            direct = True
        elif "exception_entry" in label:  # a veneer's own symbol (veneers sit far from TLS names)
            print(f"check_exc_veneers: crt0 reaches the entry through {label}: {line.strip()}")
            bad += 1
    if not direct:
        print("check_exc_veneers: no direct branch from crt0 (_start..+0x200) to __libnx_exception_entry")
        bad += 1
    if abs(entry - start) >= REACH:
        print(f"check_exc_veneers: __libnx_exception_entry at {entry:#x}, past a b's reach from _start")
        bad += 1

    # Steps 3-5: the path's own branches.
    for name in STRICT + tuple(ALLOWED):
        fstart, size = syms[name]
        for line in disasm(objdump, elf, fstart, fstart + size):
            m = BRANCH.match(line)
            if not m:
                continue
            op, label = m.group(2), m.group(4) or ""
            if op in ("br", "blr"):
                print(f"check_exc_veneers: {name}: indirect branch: {line.strip()}")
                bad += 1
                continue
            # By address, not by objdump's label: near the image's start the label is often a TLS symbol
            # with a small value (build 40's first link named the entry's own loops after t_cache).
            target = int(m.group(3), 16)
            if fstart <= target < fstart + size:
                continue  # inside the function
            if name in ALLOWED and any(addr_of.get(t) == target for t in ALLOWED[name]):
                continue
            print(f"check_exc_veneers: {name}: branch out of the function: {line.strip()}")
            bad += 1

    if bad:
        print(f"check_exc_veneers: {bad} problem(s): the fault/resume path would clobber x16/x17")
        return 1
    print(f"check_exc_veneers: clean (crt0 -> __libnx_exception_entry direct, {entry - start:#x} bytes; "
          + ", ".join(f"{n} {syms[n][1]} bytes" for n in STRICT + tuple(ALLOWED)) + "; no veneer into the path)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
