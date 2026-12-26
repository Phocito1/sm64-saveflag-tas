"""S-05 part 2/3, offline: two far steps in two consecutive frames, both onto images of the elevator (it stays solid for one frame after Mario leaves, H-0002), the second one to the
left of the camera axis. Mario then still stands on the elevator, the elevator turns (from movie poll 2250) and throws him far below the level like in the published movie, so the
exit starts at once and he does not fall for 57 frames.
    python scripts/su_two.py <seconds> <seed> [p list]     appends runs/su/two.<seed>.jsonl
Every quarter step of both steps has to land on the elevator, otherwise act_walking crashes (push_or_sidle_wall, float to int overflow)."""
import json
import math
import random
import sys
import time
import numpy as np
import su_patch
import mov_vc_farm as F
from mov_vc_solve import START, YAW0, PLAT, CAM, walk, side

M = 6                         # margin at the elevator edge
f4 = np.float32
Y1 = np.arange(-6272, -200, 16) + 8
A1 = ((Y1 & 0xFFFF) >> 4) * 2 * np.pi / 4096
S1, C1 = np.sin(A1), np.cos(A1)


def batch(r, p, n):
    """n random speed plans at once, same rules as mov_vc_farm.speeds"""
    js = F.jumps(p)
    free = [q + 1 for q in js[:-1] if q + 1 != 2222]
    sg = r.integers(-1, 2, (n, 9))
    k = r.choice([0, 0, 1, 2, 3, 4, 5], n)
    e = np.argsort(r.random((n, len(free))), 1).argsort(1) < k[:, None]
    late = r.integers(0, 6, n)
    v = np.full(n, F.V0, f4)
    for q in range(F.BASE + 1, p + 1):
        if q in js:
            i = js.index(q)
            a = (2.35 + 1.5 * (sg[:, i] if i < 9 else 0)) * np.ones(n)
            v = (v * f4(1.5)).astype(f4) + a.astype(f4)
        elif q in free:
            v = np.where(e[:, free.index(q)], (v * f4(.98)).astype(f4), v)
    for i in range(5):
        v = np.where(late > i, (v * f4(.98)).astype(f4), v)
    return v.astype(float) + 5, js, free, sg, e, late


def inside(x0, z0, dx, dz):
    rx, rz = np.mod(dx + 32768, 65536) - 32768, np.mod(dz + 32768, 65536) - 32768
    ok = True
    for k in (1, 4):
        ok = ok & (x0 + k * rx > PLAT[0] + M) & (x0 + k * rx < PLAT[1] - M) & (z0 + k * rz > PLAT[2] + M) & (z0 + k * rz < PLAT[3] - M)
    return ok


def second(p1, v, y1):
    """All second steps: yaw up to 0x800 further. -> [(yaw2, p2, camera x, distance)]"""
    y2 = np.arange(y1 - 2040, y1 + 2041, 16)
    a = ((y2 & 0xFFFF) >> 4) * 2 * np.pi / 4096
    s, c = np.sin(a), np.cos(a)
    out = []
    x0, z0 = F.s16f(p1[0]), F.s16f(p1[1])
    for i in np.nonzero(inside(x0, z0, v * s / 4, v * c / 4))[0]:
        p2, n, how = walk(p1, v, int(y2[i]), True, -760)
        if n != 4 or how != "plat":
            continue
        f1 = [START[j] + .8 * (p1[j] - START[j]) for j in (0, 1)]
        f2 = [f1[j] + .8 * (p2[j] - f1[j]) for j in (0, 1)]
        x, z = side(p2, f2)
        out.append((int(y2[i]), p2, x, z))
    return out


if __name__ == "__main__":
    secs, seed = float(sys.argv[1]), int(sys.argv[2])
    ps = [int(q) for q in sys.argv[3].split(",")] if len(sys.argv) > 3 else [2238, 2240, 2242]
    r, t0 = np.random.default_rng(seed), time.time()
    n = first = pairs = good = 0
    f = open(su_patch.ROOT / f"runs/su/two.{seed}.jsonl", "a")
    seen = set()
    while time.time() - t0 < secs:
        p = int(r.choice(ps))
        v, js, free, sg, e, late = batch(r, p, 10000)
        n += len(v)
        ii, kk = np.nonzero(inside(START[0], START[1], v[:, None] * S1 / 4, v[:, None] * C1 / 4))
        for i, k in zip(ii, kk):
            y1, vi = int(Y1[k]), float(v[i])
            p1, m, how = walk(START, vi, y1, True, -774)
            if m != 4 or how != "plat":
                continue
            first += 1
            for y2, p2, x, z in second(p1, vi, y1):
                pairs += 1
                X = p2[0] - 1224
                if x <= -79950 and z >= 22000:
                    y = -770 - X * math.sin(512 * 2 * math.pi / 65536)
                    ok = X > 0 and y < -11200 and not -32768 <= F.s16f(y) < -6500
                    good += ok
                    key = (p, round(vi, -2), y1, y2)
                    if key in seen:
                        continue
                    seen.add(key)
                    f.write(json.dumps({"p": p, "v": vi, "signs": {q: int(sg[i][j]) for j, q in enumerate(js[:9])}, "early": [q for j, q in enumerate(free) if e[i][j]], "late": int(late[i]),
                                        "yaw1": y1, "yaw2": y2, "p1": p1, "p2": p2, "x": round(x), "z": round(z), "y": round(y), "exit": bool(ok)}) + "\n")
                    f.flush()
    print(f"speeds {n} first steps {first} second steps {pairs} left enough and fast exit {good}")
