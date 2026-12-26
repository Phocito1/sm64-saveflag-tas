"""S-08: picture search. SEARCH ONLY: save states and RAM writes (L2). Camera places that inputs can reach are drawn by xh_render.py (one frame each) and tested offline at the list ends that sounds can reach, with one common RSP state
(the first write agrees between states in most cases: xh_statedep.py). A place = C buttons before the R poll + the R poll. xh_steer.py plays it with real input.
    python scripts/xh_fast.py <seconds> <seed>     -> runs/xh/fplaces.<head>.<seed>.jsonl"""
import collections, glob, json, random, sys, time
import numpy as np
import xh_lib as H
from xh_lib import L, D, HEAD
from xh_render import Render, LK
secs, seed = float(sys.argv[1]), int(sys.argv[2])
t0, rng, w, E, P = time.time(), random.Random(seed), H.Exit(), L.Eval(), H.plans()
E.ev.add(*L.P_first())
S = H.states(E)
print("states", len(S), "plans", len(P), flush=True)
sid = [i for _, i, _ in S[:1]]                                 # one state for the scan
allid = {i: k for k, i, _ in S[:40]}
ends = [e for e, _ in H.ends()]
print("ends", len(ends), hex(ends[0]), hex(ends[-1]), flush=True)
pl, t = dict(P[0], signs=[], dec=[]), None
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284)
    t = x and w.finish(x["dec"], {}, 2284, 2260)
r = Render(w, t)
r.many([r.P0] * 2)
out, n, lap, seen, say = open(D / f"fplaces.{H.TAG}.{seed}.jsonl", "a"), collections.Counter(), collections.Counter(), set(), 0
A, B = 640 * (H.LOOK[0] - H.ROW0), 640 * (H.LOOK[1] - H.ROW0)
W = dict(H.ends())
near, told, known = len(sys.argv) > 3, 0, []


def few():
    """[(R poll, camera pattern)] of the known places with a drained moat and few stars, from all heads (Mario stands up to 13 units further there, so the same pattern gives other pictures). seeds.jsonl: patterns of the wrong first walk"""
    k = {}
    for g in glob.glob(str(D / "fplaces.*.jsonl")) + [str(D / "seeds.jsonl")]:
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                s = min([h[2] for h in j["hits"] if int(h[1], 16) & 0x200] or [99])
                if s <= 64:
                    k[j["pic"]] = (j["r0"], {int(a): b for a, b in j["cam"].items()}, 12 if s < 50 else 2)
    return [x[:2] for x in k.values() for _ in range(x[2])]


BITS = np.array([bin(v & 0x7F).count("1") for v in range(256)])
poolf = open(D / f"pool.{H.TAG}.{seed}.jsonl", "a")
pop, G = [], collections.Counter()                              # breeding pool: (score, R poll, camera pattern)


def score(s):
    """Share of the 4-byte places in the lines that are read whose 48 following bytes would be a good save block (door or key 2, drained moat, under 50 stars): the block is a run of picture pixels (xh_src.py)"""
    b = np.frombuffer(s, "u1")
    c = np.concatenate([[0], np.cumsum(BITS[b])])
    i = np.arange(0, len(b) - 32, 4)
    st = c[i + 29] - c[i + 4] + BITS[b[i]]
    return float(((b[i + 3] & 0xA0 > 0) & (b[i + 2] & 2 > 0) & (st < 50)).mean())


pooled = [0]


def breed(x, g):
    """Keeps the best patterns; good ones also go to pool.*.jsonl, which all processes read (all heads: the same pattern gives nearly the same view there)"""
    pop.append((g, x[0], x[1]))
    if g > .008:
        poolf.write(json.dumps([round(g, 4), x[0], {str(a): b for a, b in x[1].items()}]) + "\n")
        poolf.flush()
    if time.time() - pooled[0] > 50 or len(pop) > 600:
        pooled[0], had = time.time(), {(p[1], str(p[2])) for p in pop}
        for q in glob.glob(str(D / "pool.*.jsonl")):
            for l in open(q):
                if l.endswith("\n"):
                    a, r0, c = json.loads(l)
                    c = {int(i): v for i, v in c.items()}
                    if (r0, str(c)) not in had:
                        had.add((r0, str(c)))
                        pop.append((a, r0, c))
        pop.sort(key=lambda p: -p[0])
        k, o = collections.Counter(), []
        for p in pop:                                           # best 100, at most 3 with about the same score
            k[round(p[0], 3)] += 1
            if k[round(p[0], 3)] <= 3 and len(o) < 100:
                o.append(p)
        pop[:] = o


def mutate(cam, r0):
    c = dict(cam)
    for _ in range(rng.randint(1, 3)):
        z = rng.random()
        if c and z < .45:
            q = rng.choice(sorted(c))
            b, d = c.pop(q), rng.choice((-2, -1, 1, 2))
            if HEAD + 2 <= q + d < r0:
                c[q + d] = b
        elif c and z < .6:
            c.pop(rng.choice(sorted(c)))
        elif c and z < .7:
            c[rng.choice(sorted(c))] = rng.choice((4, 2, 1))
        else:
            c.setdefault(rng.randint(HEAD + 2, r0 - 1), rng.choice((4, 2, 1, 8)))
    return {q: b for q, b in c.items() if q - 1 not in c or c[q - 1] != b}


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, "mean score", {k: round(G["score", k] / max(1, G["n", k]), 4) for k in ("random", "bred")}, "best", [round(p[0], 3) for p in sorted(pop, key=lambda p: -p[0])[:3]], flush=True)
    t = time.time()
    cam, v = H.presses(rng, HEAD + 2, 2286, rng.randint(0, 9), (4, 2, 1, 1, 2)), []
    if rng.random() < .85:
        cam = H.pulses(rng, cam, HEAD + 2, 2284, rng.randint(1, 4))
    w.head()
    last, low = 2288, HEAD + 11
    if near:                                                    # small changes of a known place with few stars
        if time.time() - told > 45:
            told, known = time.time(), few()
        if known:
            r0, cam = rng.choice(known)
            cam, last, low = mutate(cam, r0), min(r0 + 5, 2288), r0 - 7
    elif len(pop) > 60 and rng.random() < .8:
        _, r0, cam = max(rng.sample(pop, 7), key=lambda p: p[0])
        cam, last, low = mutate(cam, r0), min(r0 + 6, 2288), r0 - 6
        G["bred walks"] += 1
    for q in range(HEAD + 1, last + 1):                         # R at poll q freezes the place reached at poll q - 1
        if q > low:
            p = w.plain.read(LK + 0x0C, 12)
            if p not in seen:
                seen.add(p)
                v.append((q, {k: c for k, c in cam.items() if k < q}, p))
        w.go(q, cam.get(q, 0))
        lap["walk"] += time.time() - t
    t = time.time()
    u, fbs = [], []
    for x, s in zip(v, r.many([x[2] for x in v])):
        n["pictures"] += 1
        h = hash(s[A:B])
        if h in seen or len(set(s[A:B][::2])) < 6:
            n["old or empty"] += 1
            continue
        seen.add(h)
        g = score(s[A:B])
        G["score", "bred" if low > HEAD + 11 else "random"] += g
        G["n", "bred" if low > HEAD + 11 else "random"] += 1
        breed(x, g)
        fbs.append(bytes(640 * H.ROW0) + s + bytes(L.FBN - 640 * H.ROW1))
        u.append(x)
    lap["draw"] += time.time() - t
    if not u:
        continue
    t = time.time()
    by = collections.defaultdict(list)
    for h in L.cells(E, sid, fbs, ends, 1):
        by[h[1]].append(h)
    n["cells"] += len(sid) * len(fbs) * len(ends)
    for j, hs in by.items():
        q, cam2, p = u[j]
        es = sorted({h[2] for h in hs})
        z = collections.defaultdict(collections.Counter)
        for h in L.cells(E, list(allid), [fbs[j]], es, 1):
            z[h[2]][f"{h[7]:08x}", L.stars(h[5:])[1], h[4]] += 1
        hit = [[hex(e), *k, round(c / len(allid), 2), round(W[e], 4)] for e in es for k, c in z[e].most_common(2)]
        pot = sum(h[4] * h[5] for h in hit)
        n["PLACES"] += 1
        out.write(json.dumps(dict(pic=H.pic(fbs[j]), head=H.TAG, r0=q, cam={str(a): b for a, b in cam2.items()}, P=p.hex(), pot=pot, hits=hit)) + "\n")
        out.flush()
        print("PLACE", H.pic(fbs[j]), "score %.4f" % score(fbs[j][640 * H.LOOK[0]:640 * H.LOOK[1]]), "pot %.1e" % pot, hit[:3], flush=True)
    lap["offline"] += time.time() - t
print("RESULT", H.TAG, seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
