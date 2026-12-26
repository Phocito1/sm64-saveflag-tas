"""S-05 part 2: the SHORT setup. Mario already walks 6 frames after the last long jump, so leg 1 can come in that frame (or the next). The jump kick and its landing (4 frames, copied from the movie)
are only needed when leg 1 comes later than p + 7: walking on the spot does not lift Mario with the elevator (10 units a frame) and a floor more than 78 above him is not found.
    python scripts/su_short.py plan <seconds> <seed> <p,p,..> <last movie poll of the bad frame>    offline, appends runs/su/short.<seed>.jsonl (line format of runs/fast/plans.*.jsonl)
Gen3.play makes the input list. TOOLING: the stick is aimed from a save state of an input-only run; the list itself is input only."""
import collections
import json
import random
import sys
import time
import numpy as np
import su_patch
import mov_vc_farm as F
from mov_vc_solve import START, YAW0, PLAT, walk, fly, turn, side, on_plat
from fast_plans import index

R = 0x00100000


def height(q):
    """Elevator top at movie poll q (runs/su/tr_base.txt)."""
    return -844 + 10 * (min(q, 2249) - 2242)


def plans(r, p, cap):
    v, signs, early, late = F.speeds(r, p)
    if late > 5:
        return
    v += 1.1 - 5
    if walk(START, v, YAW0, True, height(p))[2] != "stay":
        return
    x = np.mod(np.trunc(START[0] + v * F.SIN / 4).astype(np.int64) + 32768, 65536) - 32768
    z = np.mod(np.trunc(START[1] + v * F.COS / 4).astype(np.int64) + 32768, 65536) - 32768
    W = (F.YAWS - YAW0 + 32768) % 65536 - 32768
    for i in np.nonzero((x > PLAT[0]) & (x < PLAT[1]) & (z > PLAT[2]) & (z < PLAT[3]) & (abs(W) <= 0x1000))[0]:
        y1 = int(F.YAWS[i])
        p1, n1, r1 = walk(START, v, y1, True, height(p + 6))
        if n1 != 4 or r1 != "plat" or not on_plat(*p1, 20):
            continue
        path1 = turn(START, v, YAW0, y1, True, height(p + 6), 1)
        if path1 is None:
            continue
        leg1 = p + 6 + len(path1)
        h = height(leg1)
        for y2 in map(int, F.YAWS[abs((F.YAWS - y1 + 32768) % 65536 - 32768) <= 0x800 * (cap - leg1)]):
            p2, n2, r2 = walk(p1, v, y2, False, h)
            if r2 != "left":
                continue
            path2 = turn(p1, v, y1, y2, False, h, 16)
            if path2 is None:
                continue
            leg2, g, xs = leg1 + len(path2) + 1, START, []
            for q in [p1] * (len(path2) + 1) + [p2]:
                g = (g[0] + .8 * (q[0] - g[0]), g[1] + .8 * (q[1] - g[1]))
            pos, alive = p2, True
            xs.append(side(p2, g))
            for _ in range(3):
                if alive:
                    pos, k = fly(pos, v, y2, h)
                    alive = k == 4
                g = (g[0] + .8 * (pos[0] - g[0]), g[1] + .8 * (pos[1] - g[1]))
                xs.append(side(pos, g))
            i = next((i for i, (a, b) in enumerate(xs) if i and a <= -79900 and b >= 22000), None)
            if i is None or leg2 + i > cap or i > 2:
                continue
            yield {"p": p, "v": v, "signs": signs, "early": sorted(early), "late": late, "yaw1": y1, "yaw2": y2, "n1": len(path1), "n2": len(path2), "leg1": leg1, "leg2": leg2, "bad": leg2 + i,
                   "i": i, "xs": [round(a) for a, _ in xs], "zs": [round(b) for _, b in xs], "short": 1}


if __name__ == "__main__":
    secs, seed, ps, cap = float(sys.argv[2]), int(sys.argv[3]), [int(q) for q in sys.argv[4].split(",")], int(sys.argv[5])
    r, t0, n, best = random.Random(seed), time.time(), 0, collections.Counter()
    f = open(su_patch.ROOT / f"runs/su/short.{seed}.jsonl", "a")
    while time.time() - t0 < secs:
        n += 1
        kinds = {}
        for q in plans(r, r.choice(ps), cap):
            best[q["bad"], q["i"], q["p"], index(q["xs"][q["i"]])] += 1
            kinds.setdefault((q["yaw1"], q["n2"], round(q["xs"][q["i"]], -4), round(q["yaw2"], -9)), q)
        if kinds:
            f.write(json.dumps({"p": next(iter(kinds.values()))["p"], "plans": list(kinds.values())}) + "\n")
            f.flush()
    print("speeds", n)
    for k, c in sorted(best.items())[:40]:
        print("bad frame at movie poll %d, %d after leg 2, p %d, pan index %d:" % k, c)
