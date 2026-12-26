"""S-08: list end of the derail list for every outcome kind, and which late changes keep it. SEARCH ONLY (L2). python scripts/xh_twostage.py <seconds> <seed>  -> runs/xh/two.<head>.<seed>.jsonl"""
import collections, json, random, struct, sys, time
import xh_lib as H
from xh_lib import D, HEAD, FAR, R
from xh_why import run
secs, seed = float(sys.argv[1]), int(sys.argv[2])
rng, w, t0, UP = random.Random(seed), H.Exit(), time.time(), 2284
f = open(D / f"two.{H.TAG}.{seed}.jsonl", "a")
lap = collections.Counter()
while time.time() - t0 < secs:
    r0 = rng.randint(HEAD + 5, UP)
    x = w.trunk(r0, H.presses(rng, HEAD + 2, r0 - 1, rng.randint(0, 7)), rng, UP)
    if not x:
        continue
    v, s, S = w.g.t.speed, w.g.t.save(), []
    for j in range(24):
        dec = x["dec"] if j % 2 == 0 else w.p.decs(v, UP, x["dec"], rng, 4) or x["dec"]
        late = H.presses(rng, UP + 1, FAR, rng.randint(0, 4), (4, 4, 8, 1, 2))
        t = time.time(); w.g.t.load(s); lap["load"] += time.time() - t
        t = time.time(); y = w.finish(dec, late, UP, r0); lap["finish"] += time.time() - t
        if not y:
            continue
        t = time.time()
        w.plain.movie(w.inputs(y) + [R] * 100)
        k, a, vi, pre, _ = run(w); lap["run"] += time.time() - t
        p, z = struct.unpack(">2I", pre[2][48:56]) if pre else (0, 0)
        S.append([k, a, (p & 0xFFFFFF) + z, vi, [q for q in dec if q > UP], {str(q): c for q, c in late.items()}])
    f.write(json.dumps(dict(r0=r0, s=S)) + "\n"); f.flush()
print("RESULT", dict(lap))
