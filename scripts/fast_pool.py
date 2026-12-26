"""S-01: pool of movement plans of chosen pan classes (no emulator, plain arithmetic). python scripts/fast_pool.py <seconds> <seed> <classes>  -> runs/fast/plans.<seed>.jsonl
One line per speed plan: {"p", "plans": [..]} with all different (yaw1, n2, x) kinds."""
import json, random, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
import mov_vc_farm as F
from fast_plans import wanted, first
secs, seed, filt = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
rng, t0, n, k = random.Random(seed), time.time(), 0, 0
with open(ROOT / f"runs/fast/plans.{seed}.jsonl", "a") as f:
    while time.time() - t0 < secs:
        kinds, n = {}, n + 1
        for pl in F.plans(rng, rng.choice((2224, 2226, 2228, 2230, 2232, 2234, 2236))):
            if wanted(pl, filt, rng):
                kinds.setdefault((pl["yaw1"], pl["n2"], round(pl["xs"][1], -4), round(pl["yaw2"], -9)), pl)
        if kinds:
            k += 1
            f.write(json.dumps(dict(p=rng and next(iter(kinds.values()))["p"], cls=sorted({first(q)[1] for q in kinds.values()}), plans=[{a: (sorted(b) if isinstance(b, set) else b) for a, b in q.items()} for q in kinds.values()])) + "\n")
            f.flush()
print("speed plans tried", n, "useful", k)
