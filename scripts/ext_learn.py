"""Learn store and load regions of the US 1 Key movie (input only, stereo, power-on) and keep dense states in its fast stretches.
    python scripts/ext_learn.py     -> runs/ext/keys_movie.npy, st_<poll>.bin, learn.txt, fmax_movie.json"""
import json
import time

import numpy as np

import m64lib
from ext_lib import RUNS, Ext, dump, name, sym

STATES = set(range(200, 7600, 200)) | set(range(2180, 2276, 4)) | set(range(2396, 2434, 2)) | set(range(3500, 3576, 4)) | set(range(1796, 1836, 8)) \
    | set(range(3014, 3034, 8)) | set(range(4000, 4054, 16)) | set(range(5470, 5616, 16)) | set(range(6456, 6476, 8))
c = Ext(); c.movie(m64lib.load() + [0] * 400); c.on()
log = open(RUNS / "learn.txt", "w"); t0 = time.time(); prev = -1; stuck = 0
while c.polls < 7700 and stuck < 900:
    c.frame(); p = c.polls
    stuck = stuck + 1 if p == prev else 0
    if p != prev and p in STATES:
        dump(RUNS / f"st_{p}.bin", c.snap())
        print(p, c.vi, f"{time.time() - t0:.0f}s", "level", c.s16(sym("gCurrLevelNum")), "keys", c.d.cor_keys(None), file=log, flush=True)
    prev = p
np.save(RUNS / "keys_movie.npy", c.keys())
json.dump({f"{a:08x}": [name(a), v] for a, v in c.fmax().items()}, open(RUNS / "fmax_movie.json", "w"), indent=0)
print("end poll", c.polls, "vi", c.vi, "level", c.s16(sym("gCurrLevelNum")), "seconds", round(time.time() - t0), "keys", c.d.cor_keys(None), file=log)
