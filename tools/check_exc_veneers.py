"""Checks a linked Switch ELF: the fault/resume assembly must not branch to far symbols.

Console run5 (build 30) crashed after the EA SPORTS video because the exception entry's
`bl svcReturnFromException` had become a linker veneer (adrp x16 / add x16 / br x16) once the
machine copies grew the image past the 128 MB reach of a bl. svcReturnFromException resumes
with x9-x28 as they are at the svc, so every resumed fault came back with x16 clobbered.

Rules (exception_handler_switch.cpp, resume_ctx.h):
  __libnx_exception_entry, RexResumeFromException: no b/bl/br leaving the function at all.
  RexExceptionReturnEntry: only the bl to __libnx_exception_handler (C, x16 is free there).
Usage: check_exc_veneers.py <elf> [objdump]
Exit 0 = clean, 1 = a forbidden branch, 2 = a symbol is missing.
"""
import re
import subprocess
import sys

STRICT = ("__libnx_exception_entry", "RexResumeFromException")
ALLOWED = {"RexExceptionReturnEntry": ("__libnx_exception_handler",)}


def main():
    elf = sys.argv[1]
    objdump = sys.argv[2] if len(sys.argv) > 2 else "aarch64-none-elf-objdump"
    nm = objdump.replace("objdump", "nm")
    syms = {}
    for line in subprocess.run([nm, "-S", elf], capture_output=True, text=True, check=True).stdout.splitlines():
        p = line.split()
        if len(p) == 4 and p[3] in STRICT + tuple(ALLOWED):
            syms[p[3]] = (int(p[0], 16), int(p[1], 16))
    bad = 0
    for name in STRICT + tuple(ALLOWED):
        if name not in syms:
            print(f"check_exc_veneers: {name} not found in {elf}")
            return 2
        start, size = syms[name]
        out = subprocess.run([objdump, "-d", f"--start-address={start:#x}", f"--stop-address={start + size:#x}", elf],
                             capture_output=True, text=True, check=True).stdout
        for line in out.splitlines():
            m = re.match(r"\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(b|bl|br|blr)(?:\.\w+)?\s+(\S+)(?:\s+<([^>]+)>)?", line)
            if not m:
                continue
            op, target, label = m.group(2), m.group(3), m.group(4) or ""
            if op in ("br", "blr"):
                print(f"check_exc_veneers: {name}: indirect branch: {line.strip()}")
                bad += 1
                continue
            base = label.split("+")[0]
            if base == name or base.startswith(".L"):
                continue  # inside the function
            if name in ALLOWED and base in ALLOWED[name]:
                continue
            print(f"check_exc_veneers: {name}: branch out of the function: {line.strip()}")
            bad += 1
    if bad:
        print(f"check_exc_veneers: {bad} forbidden branch(es): the fault/resume path would clobber x16/x17")
        return 1
    print("check_exc_veneers: clean (" + ", ".join(f"{n} {syms[n][1]} bytes" for n in syms) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
