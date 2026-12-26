"""S-06: like sh_phase.py, but list end AND RSP state must agree with power-on (runs/sh/ps.<i>.z from sh_postate.py). TOOLING (L2).
    python scripts/sh_phase2.py <seconds> <seed> <jobs> <ps prefix>    -> runs/sh/head2.<seed>.z"""
import json, pathlib, pickle, random, sys, time, zlib
import sh_lib as H
from sh_lib import R, HEAD, D, L
import su_patch2 as SP
secs, seed = float(sys.argv[1]), int(sys.argv[2])
t0, rng, head = time.time(), random.Random(seed), SP.E[:HEAD]
J, w, E, T = [json.loads(l) for l in open(sys.argv[3])], H.World("none"), L.Eval(), {}
E.ev.add(*L.P_first())
for i in range(len(J)):
    p = pathlib.Path(f"{sys.argv[4]}.{i}.z")
    if p.exists():
        end, pre = pickle.loads(zlib.decompress(p.read_bytes()))
        T[i] = end, E.add(pre)[1]
m = w.plain


def score(st, floor):
    ok = bad = 0
    for i, (end, k) in T.items():
        b = w.sound(st, J[i]["tail"])
        if b and b[0] == end and b[1] and E.add(b[1])[1] == k:
            ok += 1
        else:
            bad += 1
            if len(T) - bad <= floor:
                break
    return ok, bad


best = score(w.g.s[0], -1)[0]
print("truths", len(T), "Gen state", best, flush=True)
n, pool = 0, []
from tas import Tas
import n64
while time.time() - t0 < secs:
    if len(pool) < 2:                                   # a new start: power-on is not possible twice in one process, so go back to an early state of Gen's own run
        src = w.g.s[0] if not pool else rng.choice(pool)
    n += 1
    a = rng.choice(pool) if pool and rng.random() < .8 else None
    if a is None:
        if not hasattr(w, "early"):
            d = n64.N64.__new__(n64.N64)                # second init of the plain core in this process
            old = n64.DLL
            n64.DLL = n64.ROOT / "external/n64headless/libn64.dll"
            d.__init__()
            n64.DLL = old
            w.g.t.m = w.plain = m = d
            m.movie(head + [R] * 400)
            w.early = sorted(rng.sample(range(250, 4700), 5))
            while m.polls < HEAD:
                m.frame()
                if m.vi in w.early:
                    pool.append(m.save())
            c = m.save()
        else:
            continue
    else:
        m.load(a)
        m.movie(head + [R] * 400)
        stop = rng.randint(a[0] + 1, 4830) if a[0] < 4800 and rng.random() < .5 else None
        while m.polls < HEAD:
            m.frame()
            if m.vi == stop and len(pool) < 14:
                pool.append(m.save())
        c = m.save()
    s = score(c, best)
    if s[0] > best:
        best = s[0]
        (D / f"head2.{seed}.z").write_bytes(zlib.compress(pickle.dumps(c), 1))
        print(round(time.time() - t0), "candidate", n, "right", s, "from", a and a[0], flush=True)
print("RESULT candidates", n, "best", best, "of", len(T), flush=True)
