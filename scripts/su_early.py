"""S-05 part 2, offline: how EARLY can the second far step come? Same rules as search/mov_vc_farm.py plans(), but every p, also no turn frame before leg 1, and the bad pan may already be in the frame of leg 2.
    python scripts/su_early.py <seconds> <seed> <p,p,..> <max movie poll of the bad frame>   appends runs/su/early.<seed>.jsonl (line format of runs/fast/plans.*.jsonl)"""
import collections
import json
import random
import sys
import time
import numpy as np
import su_patch
import mov_vc_farm as F
from mov_vc_solve import START, YAW0, PLAT, LAST_LEG1, walk, fly, turn, side, on_plat
from fast_plans import index

secs, seed, ps, cap = float(sys.argv[1]), int(sys.argv[2]), [int(q) for q in sys.argv[3].split(",")], int(sys.argv[4])
r, t0, n, best = random.Random(seed), time.time(), 0, collections.Counter()
f = open(su_patch.ROOT / f"runs/su/early.{seed}.jsonl", "a")
W = (F.YAWS - YAW0 + 32768) % 65536 - 32768


def plans(p):
    v, signs, early, late = F.speeds(r, p)
    if walk(START, v, YAW0, True, -850)[2] != "stay":
        return
    x = np.mod(np.trunc(START[0] + v * F.SIN / 4).astype(np.int64) + 32768, 65536) - 32768
    z = np.mod(np.trunc(START[1] + v * F.COS / 4).astype(np.int64) + 32768, 65536) - 32768
    for i in np.nonzero((x > PLAT[0]) & (x < PLAT[1]) & (z > PLAT[2]) & (z < PLAT[3]) & (abs(W) < 0x800 * 6))[0]:
        y1 = int(F.YAWS[i])
        p1, n1, r1 = walk(START, v, y1, True, -830)
        if r1 != "plat" or abs(p1[0]) + abs(p1[1]) < 60000 or not on_plat(*p1, 25):
            continue
        if n1 != 4 and abs(v) / 4 > 16384:
            crash = True                         # push_or_sidle_wall: float to int overflow (S-05); hits so far had n1 = 4 or left the ground
        else:
            crash = False
        path1 = turn(START, v, YAW0, y1, True, -830, 9)
        if path1 is None or p + 10 + len(path1) > LAST_LEG1:
            continue
        leg1 = p + 10 + len(path1)
        for y2 in map(int, F.YAWS[abs((F.YAWS - y1 + 32768) % 65536 - 32768) <= 0x800 * (cap - leg1)]):
            p2, n2, r2 = walk(p1, v, y2, False, -800)
            if r2 != "left":
                continue
            path2 = turn(p1, v, y1, y2, False, -800, 16)
            if not path2:
                continue
            leg2 = leg1 + len(path2) + 1
            g, xs = START, []
            for q in [p1] * (len(path2) + 1) + [p2]:
                g = (g[0] + .8 * (q[0] - g[0]), g[1] + .8 * (q[1] - g[1]))
            pos, alive = p2, True
            xs.append(side(p2, g))
            for _ in range(3):
                if alive:
                    pos, k = fly(pos, v, y2, -800)
                    alive = k == 4
                g = (g[0] + .8 * (pos[0] - g[0]), g[1] + .8 * (pos[1] - g[1]))
                xs.append(side(pos, g))
            i = next((i for i, (a, b) in enumerate(xs) if a <= -79900 and b >= 22000), None)
            if i is None or leg2 + i > cap:
                continue
            yield leg2 + i, {"p": p, "v": v, "signs": signs, "early": sorted(early), "late": late, "yaw1": y1, "yaw2": y2, "n1": len(path1), "n2": len(path2), "steps1": n1, "crash": crash, "bad": leg2 + i,
                             "leg2": leg2, "i": i, "xs": [round(a) for a, _ in xs]}


while time.time() - t0 < secs:
    n += 1
    kinds = {}
    for bad, q in plans(r.choice(ps)):
        best[bad, q["i"], q["p"], q["steps1"], index(q["xs"][q["i"]])] += 1
        kinds.setdefault((q["yaw1"], q["n2"], round(q["xs"][q["i"]], -4)), q)
    if kinds:
        f.write(json.dumps({"p": next(iter(kinds.values()))["p"], "plans": list(kinds.values())}) + "\n")
        f.flush()
print("speeds", n)
for k, c in sorted(best.items())[:40]:
    print("bad frame at movie poll %d, %d after leg 2, p %d, quarter steps of leg 1 %d, pan index %d:" % k, c)
