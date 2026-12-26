"""S-08: which outcomes do sounds reach? SEARCH ONLY (L2). python scripts/xh_sound.py <seconds> <seed>   -> runs/xh/joint/<head>.<seed>.jsonl
One trunk (camera, R poll, speed) up to poll 2284, then 20 ends with other stick-back polls and late C buttons. kinds: std = the normal long read at the list end, odd = another long read, none = no long read."""
import collections, json, random, sys, time
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, R
from xh_why import run
secs, seed = float(sys.argv[1]), int(sys.argv[2])
rng, w, E, t0, n = random.Random(seed), H.Exit(), L.Eval(), time.time(), collections.Counter()
E.ev.add(*L.P_first())
f, UP = open(D / f"joint/{H.TAG}.{seed}.jsonl", "a"), 2284
while time.time() - t0 < secs:
    r0 = rng.randint(HEAD + 5, UP)
    pr = {**H.presses(rng, HEAD + 2, r0 - 1, rng.randint(0, 7)), **H.presses(rng, r0, UP, rng.randint(0, 2), (4, 8))}
    x = w.trunk(r0, pr, rng, UP)
    if not x:
        n["no plan"] += 1
        continue
    v, s, S = w.g.t.speed, w.g.t.save(), []
    for j in range(20):
        dec = x["dec"] if j % 3 == 0 else w.p.decs(v, UP, x["dec"], rng, 4) or x["dec"]
        late = H.presses(rng, UP + 1, FAR, rng.randint(0, 4), (4, 4, 8, 1, 2))
        w.g.t.load(s)
        t = w.finish(dec, late, UP, r0)
        if not t:
            n["missed"] += 1
            continue
        w.plain.movie(w.inputs(t) + [R] * 100)
        k, a, vi, pre, _ = run(w)
        n[k] += 1
        st = None
        if k == "std" and pre:
            i, st = E.add(pre)
            if i >= 0:
                H.keep(E, i, st)
                E.d.fe_drop(i)
        S.append([a if k == "std" else 0, st, k, a, [q for q in dec if q > UP], {str(q): c for q, c in late.items()}])
    f.write(json.dumps(dict(head=H.TAG, trunk=x, s=S)) + "\n")
    f.flush()
print("RESULT", H.TAG, seed, dict(n), flush=True)
