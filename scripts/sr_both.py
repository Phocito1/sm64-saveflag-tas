"""S-19: which stored places also write the target when the sound list lies in the second buffer (phase cm366: ends 0x1D4F00-0x1D58FF)? Offline model, L2.  python scripts/sr_both.py"""
import collections, glob, json, zlib
from sr_lib import *
E = evaluator(); PR, *_ = pairs(E, 30); PIC = {}
for g in glob.glob(str(D / "places.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"): j = json.loads(l); PIC.setdefault((j["pic"], j["r0"]), full(zlib.decompress(bytes.fromhex(j["fb"]))[640 * ROW0:640 * ROW1]))
A, B = list(range(0x1D1B80, 0x1D2400, 8)), list(range(0x1D4F00, 0x1D5900, 8)); print("pictures", len(PIC), "states", len(PR))
for k, fb in PIC.items():
    for nm, es in (("first", A), ("second", B)):
        c = collections.Counter(); near = collections.Counter()
        for x in writes(E, [i for i, *_ in PR], [fb], es):
            for t, d in fits(x):
                if d == 0: c[t, hex(x[2])] += 1
                elif abs(d) < 0x100: near[t, d, hex(x[2])] += 1
        print(*k, nm, dict(c), "near", near.most_common(3), flush=True)
