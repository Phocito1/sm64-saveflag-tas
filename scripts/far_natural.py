"""H-0005, natural evidence: play a movie from power-on, then random input, and log every note pan.

Input only. No memory is written.
    python scripts/far_natural.py <movie.json> <out.json> <seed> <extra game frames>
"""
import json
import sys
import time

import far_lib as F
from n64 import N64, sym
from tas import Tas

movie, out, seed, extra = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
entries = Tas.load_movie(movie) + F.random_inputs(seed, extra)
m = N64()
w = F.Watch(m)
w.attach()
t0 = time.time()
levels = {}


def level():
    k = f"{m.s16(sym('gCurrLevelNum'))}/{m.s16(sym('gCurrAreaIndex'))}"
    levels[k] = levels.get(k, 0) + 1


end = F.play(m, w, entries, on_frame=level)
rep = w.report()
rep |= {"movie": movie, "seed": seed, "extra": extra, "end": end, "vi": m.vi, "polls": m.polls,
        "sound_mode": m.u8(sym("gSoundMode")), "frames_per_level_area": levels, "seconds": round(time.time() - t0, 1)}
open(out, "w").write(json.dumps(rep, indent=1))
print(f"seed {seed} {end} vi {m.vi} polls {m.polls} mode {rep['sound_mode']} levels {levels} {rep['seconds']}s")
print(F.summary(rep), flush=True)
