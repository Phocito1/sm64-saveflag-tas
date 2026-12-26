"""Learn which regions every store instruction writes during the US 1 Key movie (stereo, input only) and keep states for branching.

    python scripts/cor_learn.py [last poll]      -> runs/cor/keys_movie.npy, runs/cor/st_<poll>.bin, runs/cor/learn.txt
"""
import sys
import time

import numpy as np

import m64lib
from cor_lib import RUNS, Cor, dump
from n64 import sym

last = int(sys.argv[1]) if len(sys.argv) > 1 else 7700
STATES = set(range(200, 7600, 100))
c = Cor()
e = m64lib.load()
c.movie(e + [0] * 400)
c.on()
log = open(RUNS / "learn.txt", "w")
t0, lv = time.time(), sym("gCurrLevelNum")
prev, stuck = -1, 0
while c.polls < last and stuck < 900:
    c.frame()
    p = c.polls
    stuck = stuck + 1 if p == prev else 0
    if p != prev and p in STATES:
        dump(RUNS / f"st_{p}.bin", c.snap())
        w = c.watch()
        print(f"poll {p} vi {c.vi} t {time.time() - t0:.0f}s level {c.s16(lv)} keys {c.d.cor_keys(None)}", {k: v[:2] for k, v in w.items()}, file=log, flush=True)
    prev = p
np.save(RUNS / "keys_movie.npy", c.keys())
np.save(RUNS / "sites_movie.npy", c.sites())
for ev in c.events():
    print(ev, file=log)
print("end poll", c.polls, "vi", c.vi, "level", c.s16(lv), "seconds", round(time.time() - t0), file=log)
