"""Fuzz controller input from states of the US 1 Key movie and log every store, load or call the watch has not seen before.

    python scripts/cor_fuzz.py <tag> <seed> <minutes> [lo poll] [hi poll] [polls per trial] [force]
Branch states are save states of the input-only movie, so a hit is an input-only state only after a replay from power-on.
"force" also writes Mario's speed or position at the start of a trial: research only (L2).
Output: runs/cor/fuzz_<tag>_<seed>.jsonl, one line per trial.
"""
import json
import math
import random
import sys
import time

import numpy as np

from cor_lib import RUNS, Cor, read
from far_lib import random_inputs
from n64 import START, Z, A, R, pad, sym

tag, seed, minutes = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
lo, hi = (int(v) for v in (sys.argv[4:6] if len(sys.argv) > 5 else (1700, 7500)))
length = int(sys.argv[6]) if len(sys.argv) > 6 else 120
force = "force" in sys.argv
rnd = random.Random(seed)
c = Cor()
c.frame(5)
keys = [np.load(p) for p in sorted(RUNS.glob("keys_*.npy"))]
base = np.unique(np.concatenate(keys))
states = sorted(int(p.stem[3:]) for p in RUNS.glob("st_*.bin") if lo <= int(p.stem[3:]) <= hi)
cache = {}
M, LV, T, OBJ = sym("gMarioStates"), sym("gCurrLevelNum"), sym("gGlobalTimer"), sym("gMarioObject")
c.reset_keys(base)
out = open(RUNS / f"fuzz_{tag}_{seed}.jsonl", "a")
end = time.time() + 60 * minutes


def tail(kind, n, s):
    if kind == "random":
        return random_inputs(s, n)
    r = random.Random(s)
    v = []
    while len(v) < n:
        x, y, k = r.choice([-80, 0, 80]), r.choice([-80, 0, 80]), r.random()
        for i in range(r.randint(6, 40)):
            if kind == "jumps":                       # long jump spam, the way speed is built
                v.append(pad(Z | (A if i % 2 else 0) | (R if k < .5 else 0), x, y))
            elif kind == "pause":                     # pause at odd moments
                v.append(pad((START if r.random() < .15 else 0) | (A if r.random() < .3 else 0) | r.choice([0, 1, 2, 4, 8, R]), x, y))
            else:                                     # mash everything
                v.append(pad(r.getrandbits(16) & r.getrandbits(16) & 0xFF3F, r.randint(-80, 80), r.randint(-80, 80)))
    return v[:n]


n = 0
while time.time() < end:
    p = rnd.choice(states)
    if p not in cache:
        if len(cache) > 12:
            cache.pop(next(iter(cache)))
        cache[p] = read(RUNS / f"st_{p}.bin")
    kind, s = rnd.choice(["random", "random", "jumps", "pause", "mash"]), rnd.getrandbits(32)
    c.back(cache[p])
    c.on(True)
    c.events(), c.watch()
    t = tail(kind, length, s)
    c.movie([0] * c.polls + t + [0] * 100000)
    forced = None
    if force:
        k = rnd.random()
        if k < .5:
            forced = ("speed", rnd.choice([-1, 1]) * 2.0 ** rnd.uniform(6, 24))
            c.wf32(M + 0x54, forced[1])
        else:
            forced = ("pos", [rnd.randint(-40, 40) * 65536.0 for _ in range(2)])
            for off, d in zip((0x3C, 0x44), forced[1]):
                c.wf32(M + off, c.f32(M + off) + d)
    p0, stuck, last, vis, far, fast, obj = c.polls, 0, -1, 0, 0, 0, 0
    while c.polls < p0 + length and vis < 6 * length and stuck < 60:
        c.frame()
        vis += 1
        g = c.u32(T)
        stuck, last = (stuck + 1 if g == last else 0), g
        x, z, v = abs(c.f32(M + 0x3C)), abs(c.f32(M + 0x44)), abs(c.f32(M + 0x54))
        far, fast = max(far, x if x == x else 0, z if z == z else 0), max(fast, v if v == v else 0)
    ev = c.events()
    n += 1
    rec = dict(n=n, state=p, kind=kind, s=s, forced=forced, polls=c.polls - p0, vis=vis, hang=stuck >= 60, level=c.s16(LV),
               far=round(far), fast=round(fast), watch={k: w for k, w in c.watch().items() if w[1] > -10 ** 11}, ev=ev)
    out.write(json.dumps(rec) + "\n")
    out.flush()
print("trials", n)
