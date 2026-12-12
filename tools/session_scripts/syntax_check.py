"""Syntax-check files with the build folder's own compile commands (-fsyntax-only, no object written).
Usage: python syntax_check.py <compile_commands.json> <suffix> [<suffix> ...]"""
import json, shlex, subprocess, sys

cc = json.load(open(sys.argv[1]))
rc = 0
for suffix in sys.argv[2:]:
    for e in cc:
        f = e["file"].replace("\\", "/")
        if not f.endswith(suffix):
            continue
        cmd = e.get("command")
        args = shlex.split(cmd, posix=False) if cmd else list(e["arguments"])
        out = []
        skip = False
        for a in args:
            if skip:
                skip = False
                continue
            if a == "-o":
                skip = True
                continue
            if a.startswith("-o") and len(a) > 2:
                continue
            if a in ("-MD", "-MMD"):
                continue
            if a == "-MF" or a == "-MT" or a == "-MQ":
                skip = True
                continue
            out.append(a.strip('"'))
        out.append("-fsyntax-only")
        print("==", f, flush=True)
        r = subprocess.run(out, cwd=e["directory"], capture_output=True, text=True)
        print(r.stdout[-4000:], r.stderr[-6000:])
        print("exit", r.returncode, flush=True)
        rc |= r.returncode
        break
sys.exit(rc)
