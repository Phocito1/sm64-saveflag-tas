"""S-05 part 3, offline: plans where leg 1 lands on the elevator image exactly one parallel universe to the east (+65536 in x) in the frame before the elevator starts to turn
(movie poll 2249). The turn (512 angle units per frame, checkerboard_platform.inc.c) then moves Mario down by about 65536 * sin(2.8 deg) = 3216 (platform_displacement.c), so he has
only about 515 units left to fall to the death plane limit instead of 3660.
    python scripts/su_plans.py <seconds> <seed> [first poll of leg 1 = 2249]     appends runs/su/plans.<seed>.jsonl"""
import json
import math
import random
import sys
import time
import numpy as np
import su_patch  # noqa: F401
import mov_vc_farm as F
from mov_vc_solve import START, YAW0, PLAT, walk, fly, turn, side, on_plat

LEG1 = 2249
A512 = 512 * 2 * math.pi / 65536


def displaced(x, y, z):
    ox, oy = x - 1224, y - (-774 - 51)
    return x - ox * (1 - math.cos(A512)) + oy * math.sin(A512), y - ox * math.sin(A512), z


def plans(r, p, most=9):
    v, signs, early, late = F.speeds(r, p)
    if walk(START, v, YAW0, True, -850)[2] != "stay":
        return
    x, z = START[0] + v * F.SIN / 4, START[1] + v * F.COS / 4
    zz = np.mod(np.trunc(z).astype(np.int64) + 32768, 65536) - 32768
    for i in np.nonzero((x > 65536 + PLAT[0] + 10) & (x < 65536 + PLAT[1] - 10) & (zz > PLAT[2] + 10) & (zz < PLAT[3] - 10))[0]:
        y1 = int(F.YAWS[i])
        p1, n1, r1 = walk(START, v, y1, True, -830)
        if r1 != "plat" or n1 != 1 or not on_plat(*p1, 10):
            continue
        path1 = turn(START, v, YAW0, y1, True, -830, LEG1 - p - 10)
        if path1 is None:
            continue
        x2, h2, z2 = displaced(p1[0], -774, p1[1])
        d1 = (x2, z2)
        for y2 in range(y1 - 0x800 * most, y1 + 0x800 * most, 16):
            y2 = F.s16f(y2)
            p2, n2, r2 = walk(d1, v, y2, False, h2)
            if r2 != "left":
                continue
            path2 = turn(d1, v, y1, y2, False, h2, most)
            if path2 is None:
                continue
            f, xs, pos, alive = START, [], p2, True
            for q in [p1] + [d1] * len(path2) + [p2]:
                f = (f[0] + .8 * (q[0] - f[0]), f[1] + .8 * (q[1] - f[1]))
            xs.append(side(p2, f))
            for _ in range(3):
                if alive:
                    pos, n = fly(pos, v, y2, h2)
                    alive = n == 4
                f = (f[0] + .8 * (pos[0] - f[0]), f[1] + .8 * (pos[1] - f[1]))
                xs.append(side(pos, f))
            if any(a <= -79900 and b >= 22000 for a, b in xs[1:3]):
                yield {"p": p, "v": v, "signs": signs, "early": sorted(early), "late": late, "yaw1": y1, "yaw2": y2, "n1": len(path1), "n2": len(path2), "xs": [round(a) for a, _ in xs],
                       "wait": LEG1 - p - 10 - len(path1)}


if __name__ == "__main__":
    secs, seed = float(sys.argv[1]), int(sys.argv[2])
    if len(sys.argv) > 3:
        LEG1 = int(sys.argv[3])
    r, t0, n, k = random.Random(seed), time.time(), 0, 0
    with open(su_patch.ROOT / f"runs/su/plans.{seed}.jsonl", "a") as f:
        while time.time() - t0 < secs:
            n += 1
            P = list(plans(r, r.choice((2236, 2238))))
            if P:
                k += 1
                best = min(q["n2"] for q in P)
                P = [q for q in P if q["n2"] <= best + 1]
                f.write(json.dumps({"best": best, "plans": r.sample(P, min(6, len(P)))}) + "\n")
                f.flush()
    print("speeds", n, "with plans", k)
