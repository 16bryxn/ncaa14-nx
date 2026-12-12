"""Names the guest function holding each address (the nearest function start at or below it).
Usage: python fn_of.py ADDR...   (hex)"""
import bisect
import json
import sys

starts = sorted(int(k, 16) for k in json.load(open("D:/ncaa14/ncaa14-nx/app/generated/codegen.partition.json"))["assignments"])
for a in sys.argv[1:]:
    x = int(a, 16)
    i = bisect.bisect_right(starts, x) - 1
    print(f"{a} in sub_{starts[i]:08X} (+0x{x - starts[i]:X})")
