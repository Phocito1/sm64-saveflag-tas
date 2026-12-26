"""H-0002, VCUtM: make many different input-only triggers and record what each one does.

    python search/mov_vc_farm.py <last long jump poll p> <seconds> [seed]
Appends one JSON line per try to runs/mov_vc_triggers_<p>.jsonl (rerun continues with new random plans).
Speed is tuned with the stick during earlier long jumps (+-1.5 each, then multiplied) and with x0.98 landing frames.
Planning uses the rules in mov_vc_solve.py; each plan is then played in the emulator from movie poll 2190 (state for
searching only). "tail" is the full input from movie poll 2191 on; replay from power-on with search/mov_verify.py.
"""
import json
import random
import sys
import time
import numpy as np
from mov_common import *
from mov_vc_solve import (CAM, LAST_LEG1, PLAT, START, YAW0, f4, fly, g, on_plat, s16f, side, turn, walk)
from mov_vc_base import load
from mov_vc_try import Runner, aim, SHIFT

BASE, V0 = 2190, -316.28      # from here on Mario's position does not change until leg 1

YAWS = np.arange(-32768, 32768, 16) + 8
ANG = ((YAWS & 0xFFFF) >> 4) * 2 * np.pi / 4096
SIN, COS = np.sin(ANG), np.cos(ANG)


def jumps(p):
    """Polls with a long jump after 2190, as in the movie: odd up to 2221, even from 2224 on."""
    return [q for q in range(BASE + 1, 2222, 2)] + [q for q in range(2224, p + 1, 2)]


def speeds(r, p):
    """One random speed plan: (V after landing frames and kick, stick signs, early decays, late decays)."""
    js = jumps(p)
    signs = {q: r.choice((-1, 0, 1)) for q in js[:9]}
    early = set(r.sample([q + 1 for q in js[:-1] if q + 1 != 2222], r.choice((0, 0, 1, 2, 3))))
    late = r.randint(0, 7)
    v = f4(V0)
    for q in range(BASE + 1, p + 1):
        if q in js:
            v = f4(f4(v * f4(1.5)) + f4(2.35 + 1.5 * signs.get(q, 0)))
        elif q in early:
            v = f4(v * f4(.98))
    for _ in range(late):
        v = f4(v * f4(.98))
    return float(v) + 5, signs, early, late


def plans(r, p):
    v, signs, early, late = speeds(r, p)
    if walk(START, v, YAW0, True, -850)[2] != "stay":
        return
    x = np.mod(np.trunc(START[0] + v * SIN / 4).astype(np.int64) + 32768, 65536) - 32768
    z = np.mod(np.trunc(START[1] + v * COS / 4).astype(np.int64) + 32768, 65536) - 32768
    for i in np.nonzero((x > PLAT[0]) & (x < PLAT[1]) & (z > PLAT[2]) & (z < PLAT[3]))[0]:
        y1 = int(YAWS[i])
        p1, n1, r1 = walk(START, v, y1, True, -830)
        if r1 != "plat" or abs(p1[0]) + abs(p1[1]) < 60000 or not on_plat(*p1, 25):
            continue
        path1 = turn(START, v, YAW0, y1, True, -830, 9)
        if not path1 or p + 10 + len(path1) > min(LAST_LEG1, p + 14):
            continue
        for y2 in map(int, YAWS):
            p2, n2, r2 = walk(p1, v, y2, False, -800)
            if r2 != "left":
                continue
            path2 = turn(p1, v, y1, y2, False, -800, 16)
            if not path2:
                continue
            f, xs = START, []
            for q in [p1] * (len(path2) + 1) + [p2]:
                f = (f[0] + .8 * (q[0] - f[0]), f[1] + .8 * (q[1] - f[1]))
            pos, alive = p2, True
            xs.append(side(p2, f))
            for _ in range(3):
                if alive:
                    pos, n = fly(pos, v, y2, -800)
                    alive = n == 4
                f = (f[0] + .8 * (pos[0] - f[0]), f[1] + .8 * (pos[1] - f[1]))
                xs.append(side(pos, f))
            if any(a <= -79900 and b >= 22000 for a, b in xs[1:3]):
                yield {"p": p, "v": v, "signs": signs, "early": sorted(early), "late": late, "yaw1": y1, "yaw2": y2,
                       "n1": len(path1), "n2": len(path2), "xs": [round(a) for a, _ in xs]}


class Farm(Runner):
    def __init__(self):
        super().__init__(first=BASE)

    def play(self, pl, kick_at):
        t = self.t
        t.load(self.s)
        t.m.dma_log(True)
        js, start, p = jumps(pl["p"]), len(t.log), pl["p"]
        self.all_bad, self.longs, self.first = [], 0, None

        def go(b, x=0, y=0):
            q = self.step(b, x, y, False)
            self.all_bad += [round(v, 3) for v in self.bad]
            n = sum(1 for d in t.m.dma_log(True) if d[4])
            if self.bad and self.first is None:
                self.first = (self.poll(), q.vi, round(q.cam[0]), round(q.cam[2]))
            self.longs += n
            return q
        stopped = False
        try:
            for q in range(BASE + 1, p + 1):
                r = R if q >= 2222 else 0
                if q in js:
                    sg = pl["signs"].get(q, 0)
                    go(Z | A | r, *(aim(t, s16f(YAW0 + (0 if sg > 0 else 0x8000)), ) if sg else (0, 0)))
                else:
                    go(Z | r, 0, -80 if q in pl["early"] else 0)
            for i in range(5):
                go(Z | R | A, 0, -80 if i < pl["late"] else 0)
            go(R | A, *aim(t, pl["yaw1"]))
            go(R | A | B)
            for i in range(3):
                go(R, 0, -80 if i < pl["late"] - 5 else 0)
            for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 3, pl["yaw2"])):
                far = self.q.pos
                for _ in range(n):
                    q = go(R, *aim(t, yaw))
                    if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                        break
                else:
                    return None
            self.leg2 = (self.poll(), q.vi, round(q.cam[0]))
            for i in range(12):
                go(R | (B if i == kick_at else 0))
        except RuntimeError:
            stopped = True
        return {"leg2": self.leg2, "first_bad": self.first, "bad": len(self.all_bad), "pans": sorted(set(self.all_bad))[:6],
                "longs": self.longs, "stopped": stopped, "tail": [f"{v:08x}" for v in t.log[start:]]}


if __name__ == "__main__":
    p, secs = int(sys.argv[1]), float(sys.argv[2])
    out = ROOT / f"runs/mov_vc_triggers_{p}.jsonl"
    done = len(out.read_text().splitlines()) if out.exists() else 0
    seed = (int(sys.argv[3]) if len(sys.argv) > 3 else 1) * 1000 + p + done * 7919
    r = random.Random(seed)
    farm, t0 = Farm(), time.time()
    count = {"speeds": 0, "plans": 0, "tries": 0, "missed": 0, "hits": 0}
    while time.time() - t0 < secs:
        count["speeds"] += 1
        found = list(plans(r, p))
        count["plans"] += len(found)
        r.shuffle(found)
        found.sort(key=lambda q: not any(-92000 <= x <= -79900 for x in q["xs"][1:2]))   # index -1 first
        for pl in found[:4]:
            count["tries"] += 1
            k = 0 if pl["xs"][1] <= -79900 else 1
            res = farm.play(pl, k)
            if res is None:
                count["missed"] += 1
                continue
            count["hits"] += res["bad"] > 0
            with out.open("a") as f:
                f.write(json.dumps({"seed": seed, "kick_at": k, "plan": pl, **res}) + "\n")
    print(p, "seed", seed, count, flush=True)
