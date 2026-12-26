"""S-05, offline: drop plans in which some frame before leg 1 (long jumps, landings) would already step onto a floor. python scripts/su_filter.py <head dir> <last bad poll> <out.jsonl> <plans.jsonl ...>"""
import collections
import json
import sys
import numpy as np
import su_patch
import mov_vc_solve as S0
import mov_vc_farm as F
from fast_plans import index
f4, d, last, seen, c, C, H = np.float32, su_patch.ROOT / sys.argv[1], int(sys.argv[2]) - 53, set(), collections.Counter(), collections.Counter(), {}
out = open(su_patch.ROOT / sys.argv[3], "w")


def clean(q, B):
    v, js, st = f4(B["v0"]), list(range(B["base"] + 1, q["p"] + 1, 2)), tuple(B["start"])
    S0.START = st
    signs, early = {int(k): s for k, s in q["signs"].items()}, set(q["early"])
    for p in range(B["base"] + 1, q["p"] + 6):
        if p in js:
            v = f4(f4(v * f4(1.5)) + f4(2.35 + 1.5 * signs.get(p, 0)))
        elif p in early or q["p"] < p <= q["p"] + q["late"]:
            v = f4(v * f4(.98))
        h = min(B["height0"] + 10 * (p - B["base"]), -774)
        if p in js and S0.walk(st, float(v) + 2, B["yaw0"], True, h)[2] != "stay":        # the frame of the jump itself
            return False
        if S0.walk(st, float(v), B["yaw0"], True, h)[2] != "stay":
            return False
    return True


for f in sys.argv[4:]:
    for l in open(f):
        for q in json.loads(l)["plans"]:
            k = (q["base"], round(q["v"], 1), q["yaw1"], q["yaw2"])
            if q["bad"] > last or k in seen or not (d / q["base"]).exists():
                continue
            seen.add(k)
            B = H.get(q["base"]) or H.setdefault(q["base"], json.load(open(d / q["base"])))
            ok = clean(q, B)
            c[ok] += 1
            if ok:
                C[q["bad"] + 53, index(q["xs"][1]), q["base"], q["n1"]] += 1
                out.write(json.dumps({"p": q["p"], "plans": [q]}) + "\n")
print("clean", c)
for k, n in sorted(C.items())[:25]:
    print(k, n)

