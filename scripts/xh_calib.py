"""S-08 step 1: which list ends, RSP states, outcomes and pictures can the exit setup give? SEARCH ONLY (save states, L2). XH_HEAD picks the head.
    python scripts/xh_calib.py <seconds> <seed> <sounds per variant>
Per variant: random plan, R poll, C buttons before it (camera) and after it; one play with pictures, then sounds with other stick-back polls and late C buttons.
-> runs/xh/calib.<head>.<seed>.jsonl"""
import collections, json, random, sys, time
import xh_lib as H
from xh_lib import L, D, HEAD, FAR
secs, seed, cnt = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
t0, rng, w, E, P = time.time(), random.Random(seed), H.World(), L.Eval(), H.plans()
E.ev.add(*L.P_first())
f, n = open(D / f"calib.{H.TAG}.{seed}.jsonl", "a"), collections.Counter()
MID = 2271


def end(a):
    """-> [list end or 0 or None (no long DMA), state]"""
    if a is None:
        return [None, None]
    if not a[0] or not a[1]:
        return [a[0], None]
    i, k = E.add(a[1])
    if i >= 0:
        H.keep(E, i, k)
        E.d.fe_drop(i)
    return [a[0], k]


while time.time() - t0 < secs:
    pl, r0 = rng.choice(P), rng.randint(HEAD + 12, MID - 1)
    press = {**H.presses(rng, HEAD + 2, r0 - 1, rng.randint(0, 6)), **H.presses(rng, r0, MID - 1, rng.randint(0, 3))}
    w.head()
    w.walk(pl, r0, press, HEAD + 1, MID - 1)
    mid = w.g.t.save()
    late = H.presses(rng, MID, FAR - 1, rng.randint(0, 4))
    t = w.tail(pl, r0, late, MID)
    n["variants"] += 1
    if not t:
        n["missed"] += 1
        continue
    a = w.play(mid[0], t, snap=True, cap=60)
    b = end(a and (a["end"], a["snap"]))
    S = []
    same = []
    for j in range(cnt):
        pl2 = dict(pl)
        if j % 2:                                            # move some stick-back polls (landing polls 2273 .. 2299)
            free = [q for q in range(2273, 2300, 2)]
            old = [q for q in pl["dec"] if q in free]
            new = set(old)
            for _ in range(rng.randint(1, 3)):
                new.discard(rng.choice(sorted(new)))
            while len(new) < len(old):
                new.add(rng.choice(free))
            pl2["dec"] = sorted(new) + [2301, 2302]
        w.g.t.load(mid)
        t2 = w.tail(pl2, r0, H.presses(rng, MID, FAR - 1, rng.randint(0, 4)), MID)
        if not t2:
            n["sound missed"] += 1
            continue
        S.append(end(w.sound(mid[0], t2)) + [j % 2])
    r = dict(plan=pl, r0=r0, press=press, late=late, base=b, pic=a and a["pic"], alive=a and a["alive"], odd=a and a["odd"], wr=a and a["wr"], changed=a and a["changed"], s=S, tail=t)
    f.write(json.dumps(r) + "\n")
    f.flush()
print("RESULT", H.TAG, seed, dict(n), w.n, round(time.time() - t0), flush=True)
