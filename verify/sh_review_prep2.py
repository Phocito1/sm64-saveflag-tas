"""Second job list: (1) the new random S-07 inputs of my own seeds, from power-on, 5000 frames after the step. (2) richer changes after the S-06 write (R released and C buttons, several polls), seed 77.
Entry p = value the game gets when the poll counter becomes p; the S-06 derail is at poll 2294."""
import json
import pathlib
import random
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/sh_review"
R, C = 0x00100000, (0x00080000, 0x00040000, 0x00020000, 0x00010000)
jobs = [f"rate_{f.stem} ; runs/sh_review/rate/{f.name} ; end=9994 trace=2300-2304" for f in sorted((D / "rate").glob("*.json"))] + [f"rate_{f.stem} ; runs/sh_review/rate2/{f.name} ; end=9994 trace=2300-2304" for f in sorted((D / "rate2").glob("*.json"))]
rng = random.Random(77)
for i in range(32):
    s = ("in_hits.76_0", "in_hits.121_18")[i % 2]
    v = {}
    for p in range(2294, 2302):
        if rng.random() < .55:
            v[p] = (0 if rng.random() < .35 else R) | rng.choice((0,) + C + (C[0] | C[1], C[2] | C[3])) | rng.choice((0, 0, 0, 0x20000000, 0x80000000, 0x40000000, 0x00000050, 0x00005000))
    jobs.append(f"rich_{i} ; runs/sh_review/{s}.json ; end=5700 set=" + ",".join(f"{p}:{x:08x}" for p, x in v.items()))
(D / "jobs2.txt").write_text("\n".join(jobs))
print(len(jobs), "jobs")

