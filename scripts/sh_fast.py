"""S-06: fast picture farm. SEARCH ONLY: save states and RAM writes (L2). scripts/sh_render.py draws the derail picture for a camera place in about 20 ms instead of 1.4 s.
    python scripts/sh_fast.py <seconds> <seed> <threads> [states 2]        -> runs/sh/fplaces.<seed>.jsonl
Per C-button pattern one short plain run gives the camera place for every possible R poll. Each picture is tested offline at all common list ends with the most common RSP states.
A place is only a camera pattern and an R poll; scripts/sh_steer2.py then plays it with real input."""
import collections
import json
import random
import sys
import time
import sh_lib as H
from sh_lib import L, D
from sh_render import Quick, LK
from sh_scan import merged

secs, seed, th, ns = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 2
t0, rng, w, E = time.time(), random.Random(seed), H.World("none"), L.Eval()
E.ev.add(*L.P_first())
S, X, _ = merged()
ks = sorted(S, key=S.get, reverse=True)[:ns]
ids = [E.load((D / "jstates" / f"{k}.z").read_bytes()) for k in ks]
name = dict(zip(ids, ks))
ends = sorted(e for e, v in X.items() if e > 0x1D4000 and v > 4e-4)
print("states", ks, "ends", len(ends), flush=True)
rows = [json.loads(l) for l in open(D / "pics.31.jsonl")]
A, B = 184, 208
r, TPL, used = None, [], set()                              # one plan per worker (four per worker gave fewer new pictures per second): the far place of Mario turns the camera by a fraction of a pixel, that gives other pictures for the same camera place
kinds = {}
for q in rows:
    if q["pic"] != "3596a469":
        kinds.setdefault((q["plan"]["yaw2"], q["plan"]["v"]), q)
for y in sorted({k[0] for k in kinds}):                      # one plan per second yaw
    z = [k for k in sorted(kinds) if k[0] == y]
    q = kinds[z[seed * 7 % len(z)]]
    pl = q["plan"]
    if q["pic"] != "3596a469" and (pl["yaw2"], round(pl["v"] / 40)) not in used and len(TPL) < 2:
        used.add((pl["yaw2"], round(pl["v"] / 40)))
        r = Quick(w, q["tail"])
        TPL.append((pl, r, q["pic"], r.stick))
ARR = [(L.C.c_uint32 * 400000)(*([v] * 400000)) for _, _, _, v in TPL]
for g, (pl, r, k, inp) in enumerate(TPL):                    # each template must give its own real picture back after the others were loaded
    w.m.d.n64_movie(ARR[g], len(ARR[g]))
    s = [H.pic(bytes(640 * A) + x + bytes(L.FBN - 640 * B)) for x in r.many([r.P0] * 2, A, B)]
    print("template check", k, s, flush=True)
print("templates", [(q[0]["yaw2"], q[0]["v"]) for q in TPL], flush=True)
K = [q for v in H.pool().values() for q in v]
out, n, lap, say, seen = open(D / f"fplaces.{seed}.jsonl", "a"), collections.Counter(), collections.Counter(), 0, set()
R0, R1 = H.BASE + 12, 2223


NEAR, HELP = [], len(sys.argv) > 5
if HELP:                                                    # 5th argument "near": camera patterns close to the FAST places found so far, plus the states of those places
    import glob
    for g in glob.glob(str(D / "fplaces.*.jsonl")):
        for l in open(g):
            if l.endswith("\n") and (sys.argv[5] == "near" and json.loads(l)["fast"] or sys.argv[5] == "nearall" or json.loads(l)["pic"] in sys.argv[5]):
                j = json.loads(l)
                NEAR.append(({int(a): b for a, b in j["cam"].items()}, j["r0"], {h[1] for h in j["hits"]}))
    if sys.argv[5] == "near":
        old = {"d1229f85": "8154f", "ea3ac6ea": "47f6a", "a444f381": "cd992"}
        for g in glob.glob(str(D / "pics.*.jsonl")):
            for l in open(g):
                if l.endswith("\n") and json.loads(l)["pic"] in old:
                    j = json.loads(l)
                    NEAR.append(({int(a): b for a, b in j["cam"].items()}, j["r0"], {old.pop(j["pic"])}))
    for s in {s for q in NEAR for s in q[2]}:
        for f in (D / "jstates").glob(s + "*.z"):
            if f.stem not in ks:
                ks.append(f.stem)
                ids.append(E.load(f.read_bytes()))
                name[ids[-1]] = f.stem
                S.setdefault(f.stem, 1e-4)
    print("near", len(NEAR), "states", ks, flush=True)


def near():
    """camera pattern and R polls close to a known place: one or two presses moved, changed, added or dropped"""
    cam, r0, _ = rng.choice(NEAR)
    cam = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 3))):
        k = rng.choice(sorted(cam)) if cam else None
        c = rng.random()
        if c < .5 and k:
            v = cam.pop(k)
            cam[max(H.BASE + 2, min(R1 - 1, k + rng.choice((-2, -1, 1, 2))))] = v
        elif c < .65 and k:
            cam[k] = rng.choice((1, 2))
        elif c < .8 and k:
            cam.pop(k)
        else:
            cam[rng.randint(H.BASE + 2, R1 - 1)] = rng.choice((1, 2))
    return cam, max(R0, r0 - 5), min(R1, r0 + 5)


def walk_near():
    cam, a, b = near()
    pl, g, v = rng.choice(K), w.g, []
    g.t.load(g.s)
    g.start = len(g.t.log)
    w.leg(pl, 9999, cam, H.BASE, a - 1)
    for q in range(a, b + 1):
        P = w.plain.read(LK + 0x0C, 12)
        v.append((q, {k: c for k, c in cam.items() if k < q}, P))
        if q < b:
            w.leg(pl, 9999, cam, q - 1, q)
    return v


def walk():
    """[(R poll, camera pattern before it, camera place)] of 4 random C-button patterns with the same first part"""
    pl = rng.choice(K)
    first = {k: c for k, c in H.cams(rng, H.BASE + 2, R1, .85).items() if k < R0 - 1}
    g, v = w.g, []
    g.t.load(g.s)
    g.start = len(g.t.log)
    w.leg(pl, 9999, first, H.BASE, R0 - 1)
    s, start = g.t.save(), g.start
    for b in range(4):
        cam = {**first, **{k: c for k, c in H.cams(rng, H.BASE + 2, R1, .85).items() if k >= R0 - 1}}
        g.t.load(s)
        g.start = start
        for q in range(R0, R1 + 1):
            P = w.plain.read(LK + 0x0C, 12)                 # R at poll q freezes the place reached at poll q - 1
            v.append((q, {k: c for k, c in cam.items() if k < q}, P))
            if q < R1:
                w.leg(pl, 9999, cam, q - 1, q)
    return v

while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
    t = time.time()
    try:
        v = list({x[2]: x for x in (walk_near if HELP else walk)() if x[2] not in seen}.values())
    except RuntimeError:
        n["walk failed"] += 1
        continue
    seen |= {x[2] for x in v}
    lap["walk"] += time.time() - t
    t = time.time()
    fbs, v2 = [], []
    for g, (pl, r, _, inp) in enumerate(TPL if v else []):
        w.m.d.n64_movie(ARR[g], len(ARR[g]))
        fbs += [bytes(640 * A) + s + bytes(L.FBN - 640 * B) for s in r.many([x[2] for x in v], A, B)]
        v2 += [x + (g,) for x in v]
    v = v2
    lap["draw"] += time.time() - t
    t = time.time()
    u, w2 = [], []
    for x, f in zip(v, fbs):
        k = H.pic(f)
        z8 = hash(f[640 * 188:640 * 198])                   # the lines that the first task reads
        n["pictures"] += 1
        if z8 in seen:
            n["same picture"] += 1
            continue
        seen.add(z8)
        u.append((x, k))
        w2.append(f)
    if not u:
        continue
    by = collections.defaultdict(list)
    for h in L.cells(E, ids, w2, ends, th):
        by[h[1]].append(h)
    lap["offline"] += time.time() - t
    n["cells"] += len(ids) * len(w2) * len(ends)
    for j, hs in by.items():
        (q, cam, P, g), k = u[j]
        f = [int(h[7]) for h in hs]
        st = [L.stars(h[5:])[1] for h in hs]
        fast = any(a & 0x80 and a & 0x200 and s < 50 for a, s in zip(f, st))
        n["PLACES"] += 1
        n["FAST"] += fast
        z = dict(pic=k, r0=q, cam={str(a): b for a, b in cam.items()}, P=P.hex(), tplan=TPL[g][0], fast=fast, pot=sum(S[name[h[0]]] * X[h[2]] for h in hs), hits=[[hex(h[2]), name[h[0]][:5], f"{h[7]:08x}", s, h[4]] for h, s in zip(hs, st)])
        out.write(json.dumps(z) + "\n")
        out.flush()
        print("PLACE", "FAST" if fast else "", json.dumps(z['hits']), k, flush=True)
print("RESULT", seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
