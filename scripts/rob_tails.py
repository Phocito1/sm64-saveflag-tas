"""S-03: input tails that show picture 3e0aa760 at the derail, for searches in other setups. SEARCH TOOL (states). Same variants as pair_steer.py: speed decays moved
between the early jumps and the end.   python scripts/rob_tails.py <out.jsonl> <seconds> <seed> [picture]"""
import glob
import hashlib
import json
import random
import sys
import time
import pair_lib as P
from pair_gen import Gen, F, R

out, seconds, seed, PIC = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "3e0aa760"
places = {}
for f in sorted(glob.glob(str(P.ROOT / "runs/pair/farm.*.jsonl"))):
    for l in open(f):
        if '"PLACE"' in l and l.endswith("\n"):
            q = json.loads(l)
            if q["pic"] == PIC:
                places.setdefault((json.dumps(q["plan"]), q["r0"]), q)
places = [places[k] for k in sorted(places)]
g, rng, t0, HEAD = Gen(), random.Random(seed), time.time(), F.BASE + F.SHIFT
m, seen, n, ok = g.t.m, set(), 0, 0
print("places", len(places), [(q["PLACE"], q["r0"]) for q in places], "HEAD", HEAD, flush=True)
while time.time() - t0 < seconds:
    q = places[n % len(places)]
    n += 1
    pl = dict(q["plan"], signs={int(k): v for k, v in q["plan"]["signs"].items()})
    total, js = len(pl["early"]) + pl["late"], F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
    pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
    kick = rng.choice((q["kick"], q["kick"], 0, 1, 2))
    key = (n % len(places), tuple(pl["early"]), pl["late"], kick)
    if key in seen:
        continue
    seen.add(key)
    try:
        tail = g.play(pl, q["r0"], kick, {int(k): v for k, v in q["cam"].items()})
    except RuntimeError:
        tail = None
    if not tail:
        continue
    m.load(g.s[0])
    a = g.finish(tail)
    if a and a[1] == PIC:
        ok += 1
        with open(out, "a") as f:
            f.write(json.dumps(dict(id=f"{seed}_{ok}", end=hex(a[0]), wr=a[2][:4], early=pl["early"], lateholds=pl["late"], kick=kick, pic=PIC, tail=tail)) + "\n")
print("RESULT tried", n, "distinct", len(seen), "with picture", ok, flush=True)
