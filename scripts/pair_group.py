"""N-06: many movement plans with the SAME timing (last long jump poll p, turn frames n1 and n2, kick) but other speeds and directions. The fixed camera
turns towards Mario, so the direction of the first far point changes the picture while Mario and the camera stay in place until about 10 polls before the derail.
    python scripts/pair_group.py <out jobs.jsonl> <seed> <count> <p> <n1> <n2> <kick> [r0]"""
import json
import random
import sys
from pair_gen import Gen, F

if __name__ == "__main__":
    out, seed, count, p, n1, n2, kick = sys.argv[1], *map(int, sys.argv[2:8])
    r0 = int(sys.argv[8]) if len(sys.argv) > 8 else 2222
    g, rng, n, seen, miss, drawn = Gen(), random.Random(seed), 0, set(), 0, 0
    with open(out, "a") as f:
        while n < count:
            drawn += 1
            c = [q for q in F.plans(rng, p) if (q["n1"], q["n2"], 0 if q["xs"][1] <= -79900 else 1) == (n1, n2, kick)]
            rng.shuffle(c)
            for pl in c[:2]:
                if n >= count or (pl["v"], pl["yaw1"], pl["yaw2"]) in seen:
                    continue
                seen.add((pl["v"], pl["yaw1"], pl["yaw2"]))
                try:
                    t = g.play(pl, r0, kick)
                except RuntimeError:
                    t = None
                if t is None:
                    miss += 1
                    continue
                pl = {k: (list(v) if isinstance(v, (set, tuple)) else v) for k, v in pl.items()}
                f.write(json.dumps(dict(name=f"x{p}{n1}{n2}_{seed}_{n:04d}", tail=t, plan=pl, r0=r0)) + "\n")
                f.flush()
                n += 1
    print("plans", n, "missed", miss, "speed draws", drawn, flush=True)
