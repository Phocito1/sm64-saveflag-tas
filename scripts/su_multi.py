"""S-05 part 2, offline: short-setup plans on every head of a folder (su_bases.py). python scripts/su_multi.py <dir> <seconds> <seed> <last poll of the bad frame> <out.jsonl>
Line format of runs/fast/plans.*.jsonl plus "base" = head file. Polls: new menu numbering = movie poll + 53."""
import collections
import json
import pathlib
import random
import sys
import time
import su_patch
import mov_vc_solve as S0
import mov_vc_farm as F
import su_short as S
from fast_plans import index

d, secs, seed, last = su_patch.ROOT / sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) - 53
r, t0, n, best = random.Random(seed), time.time(), 0, collections.Counter()
f = open(su_patch.ROOT / sys.argv[5], "a")
files = sorted(d.glob("*.json"))
H = [json.load(open(p)) for p in files]
while time.time() - t0 < secs:
    i = r.randrange(len(H))
    B = H[i]
    F.BASE, F.V0, F.jumps = B["base"], B["v0"], lambda p: list(range(B["base"] + 1, p + 1, 2))
    S.height = lambda q: min(B["height0"] + 10 * (q - B["base"]), -774)
    for m in (S0, F, S):
        m.START, m.YAW0, m.CAM = tuple(B["start"]), B["yaw0"], (B["start"][0] - 200, B["start"][1] + 200)
    first = B["done"] - 53                              # poll of the jump that brings about 600000 to 800000
    for _ in range(300):
        n += 1
        kinds = {}
        for q in S.plans(r, first + r.choice((0, 0, 2, 2, 4)), last):
            if q["xs"][q["i"]] > -80900:                # the camera place is only known to some hundred units
                continue
            best[q["bad"] + 53, q["i"], q["p"] + 53 - B["done"], index(q["xs"][q["i"]])] += 1
            kinds.setdefault((q["yaw1"], q["n2"], round(q["xs"][q["i"]], -4), round(q["yaw2"], -9)), dict(q, base=files[i].name))
        if kinds:
            f.write(json.dumps({"p": next(iter(kinds.values()))["p"], "plans": list(kinds.values())}) + "\n")
            f.flush()
print("speeds", n, "heads", len(H))
for k, c in sorted(best.items())[:30]:
    print("bad frame at poll %d, %d after leg 2, last jump %+d from the base's, pan index %d:" % k, c)
