"""Runs a ninja compile command (a file holding the one line) with -fsyntax-only, in the build folder.
Usage: python run_cmd_syntax.py <build dir> <cmd file> [...]"""
import subprocess, sys

rc = 0
for path in sys.argv[2:]:
    line = open(path, encoding="utf-8").read().strip() + " -fsyntax-only"
    print("==", path, flush=True)
    r = subprocess.run(line, cwd=sys.argv[1], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-8000:])
    print("exit", r.returncode, flush=True)
    rc |= r.returncode
sys.exit(rc)
