"""H-0005, seeded random input from the end of a movie, in one process that reuses an in-memory state.

    python scripts/far_seeds.py <movie.json> <out.jsonl> <first seed> <last seed> <game frames> [level[:node],...]

Without levels: input only (power-on movie, then random input). The state is only a shortcut: the printed
input list replays from power-on.
With levels: RESEARCH ONLY, a forced state. sWarpDest is written once to enter that level at node 0x0A (or the given node, area 1).
Resumable: finished (level, seed) pairs in the output file are skipped.
"""
import json
import pathlib
import sys
import time

import far_lib as F
from n64 import N64, sym
from tas import Tas

movie, out = sys.argv[1], pathlib.Path(sys.argv[2])
first, last, frames = map(int, sys.argv[3:6])
levels, nodes = [0], {}
if len(sys.argv) > 6:
    levels = []
    for part in sys.argv[6].split(","):
        a, _, b = part.partition(":")
        levels.append(int(a))
        nodes[int(a)] = int(b, 0) if b else 0x0A
done = set()
if out.exists():
    done = {(r["forced_level"], r["seed"]) for r in map(json.loads, out.read_text().splitlines())}

m = N64()
base = Tas.load_movie(movie)
m.movie(base)
while m.polls < len(base):          # recompiler on: fast replay from power-on
    m.frame()
state = m.save()
print(f"replayed {movie}: vi {m.vi} level {m.s16(sym('gCurrLevelNum'))} mode {m.u8(sym('gSoundMode'))}", flush=True)

HOOK = sym("initiate_painting_warp")
WARP = sym("sWarpDest")

for seed in range(first, last + 1):
    for lvl in levels:
        if (lvl, seed) in done:
            continue
        t0 = time.time()
        m.load(state)
        w = F.Watch(m)
        w.attach()
        if lvl:
            todo = [True]

            def hook(pc):
                if pc & 0x1FFFFFFF == HOOK & 0x1FFFFFFF:
                    if todo:                    # struct WarpDest: type, levelNum, areaIdx, nodeId, arg
                        todo.pop()
                        for i, v in enumerate((1, lvl, 1, nodes[lvl])):
                            m.w8(WARP + i, v)
                        m.w32(WARP + 4, 0)
                else:
                    w.on_pan(pc)

            m.on_cpu([F.SET_PAN, HOOK], hook)
        seen = {}

        def note():
            k = f"{m.s16(sym('gCurrLevelNum'))}/{m.s16(sym('gCurrAreaIndex'))}"
            seen[k] = seen.get(k, 0) + 1

        end = F.play(m, w, [0] * m.polls + F.random_inputs(seed, frames), on_frame=note)
        rep = {"forced_level": lvl, "seed": seed, "frames": frames, "end": end, "vi": m.vi,
               "sound_mode": m.u8(sym("gSoundMode")), "frames_per_level_area": seen,
               "seconds": round(time.time() - t0, 1), "movie": movie, **w.report()}
        with out.open("a") as fh:
            fh.write(json.dumps(rep) + "\n")
        print(f"== level {lvl} seed {seed} {end} {seen} {rep['seconds']}s")
        print(F.summary(rep), flush=True)
