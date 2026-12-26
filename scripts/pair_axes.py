"""N-06 step 1: which input axes are separable? Makes camera variants of a few plans for pair_run.py.
    python scripts/pair_axes.py <out jobs.jsonl> <seed> <plans>
Families: ref (R from poll 2222), r0 (other R poll), lr (C-left or C-right at fixed polls, same number of clicks), late (C buttons in the last 20 polls)."""
import json
import random
import sys
from pair_gen import Gen, F
from n64 import CL, CR, CD, CU
g, rng = Gen(), random.Random(int(sys.argv[2]))
SLOTS = (2193, 2198, 2203, 2208, 2213)
out = open(sys.argv[1], "w")


def put(name, tail, **k):
    out.write(json.dumps(dict(name=name, tail=tail, **k)) + "\n")
    out.flush()


n = 0
while n < int(sys.argv[3]):
    c = list(F.plans(rng, rng.choice((2228, 2230, 2232, 2234, 2236))))
    if not c:
        continue
    pl = rng.choice(c)
    kick = 0 if pl["xs"][1] <= -79900 else 1
    try:
        ref = g.play(pl, 2222, kick)
    except RuntimeError:
        continue
    if ref is None:
        continue
    pl2 = {k: (list(v) if isinstance(v, (set, tuple)) else v) for k, v in pl.items()}
    put(f"p{n}_ref", ref, plan=pl2, kick=kick, lak=g.lak)
    for fam, vals in (("r0", (2196, 2204, 2212, 2219)), ("lr", (0, 5, 10, 21, 31))):
        for v in vals:
            cam = {q: CL if v >> i & 1 else CR for i, q in enumerate(SLOTS)} if fam == "lr" else {}
            try:
                t = g.play(pl, v if fam == "r0" else 2222, kick, cam)
            except RuntimeError:
                t = None
            print(n, fam, v, t and len(t), g.lak if t else "", flush=True)
            if t:
                put(f"p{n}_{fam}{v}", t, lak=g.lak)
    L = len(ref)
    for j in range(5):
        t = [int(x, 16) for x in ref]
        for q in range(L - 24, L - 4):
            if rng.random() < .2:
                t[q] |= rng.choice((CL, CR, CD, CU)) << 16
        put(f"p{n}_late{j}", [f"{x:08x}" for x in t])
        if j == 0:
            for fam, vals in (("r0", (2196, 2212)), ("lr", (0, 5, 10))):       # crossed runs, to see the interplay
                pass
    n += 1
