"""S-08: picture search around hot spots. SEARCH ONLY: save states and RAM writes (L2).
The save block of the picture kind of hit is a run of picture pixels (xh_src.py). score() counts the 4-byte places in the lines that are read which would be a good block
(door or key 2, drained moat, under 50 stars). The score is smooth in the camera place (xh_loc.py: half of it left at 6 units, a tenth at 20 to 60), so most pictures are drawn near the best places.
    python scripts/xh_hot.py <seconds> <seed>     -> runs/xh/fplaces.<head>.<seed>.jsonl (read by xh_steer.py), runs/xh/hot.<head>.<seed>.jsonl"""
import collections, glob, json, random, struct, sys, time
import numpy as np
import xh_lib as H
from xh_lib import L, D, HEAD, RB
from xh_render import Render, LK
secs, seed = float(sys.argv[1]), int(sys.argv[2])
t0, rng, w, E = time.time(), random.Random(seed), H.Exit(), L.Eval()
E.ev.add(*L.P_first())
S = H.states(E)
sid, allid = [S[0][1]], [i for _, i, _ in S[:40]]
ends, W = [e for e, _ in H.ends()], dict(H.ends())
t = None
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284)
    t = x and w.finish(x["dec"], {}, 2284, 2260)
r = Render(w, t)
r.many([r.P0] * 2)
A, B = 640 * (H.LOOK[0] - H.ROW0), 640 * (H.LOOK[1] - H.ROW0)
X = {h: json.load(open(D / f"head_{h}.json"))["start"][0] for h in range(5)}
BITS = np.array([bin(v & 0x7F).count("1") for v in range(256)])
near, M = [], collections.defaultdict(lambda: [0, 0, 0])
out, hotf = open(D / f"fplaces.{H.TAG}.{seed}.jsonl", "a"), open(D / f"hot.{H.TAG}.{seed}.jsonl", "a")
n, lap, G, seen, pool, read, say = collections.Counter(), collections.Counter(), collections.Counter(), set(), [], 0, 0


def score(s):
    b = np.frombuffer(s, "u1")
    c = np.concatenate([[0], np.cumsum(BITS[b])])
    i = np.arange(0, len(b) - 32, 4)
    st = c[i + 29] - c[i + 4] + BITS[b[i]]
    return float(((b[i + 3] & 0xA0 > 0) & (b[i + 2] & 2 > 0) & (st < 50)).mean())


def reread():
    """Hot spots of all processes, moved to this head: [score, R poll, pattern, place]. At most 4 per 25 unit cube, the best 60."""
    a = []
    for g in glob.glob(str(D / "hot.*.jsonl")):
        d = X[int(H.TAG)] - X[int(g.split(".")[-3])]
        for l in open(g):
            if l.endswith("\n"):
                s, r0, c, P = json.loads(l)
                if not d:
                    seen.add(struct.pack(">3f", *P))
                a.append((s, r0, {int(i): v for i, v in c.items()}, (P[0] + d, P[1], P[2])))
    a.sort(key=lambda q: -q[0])
    k, o, near[:] = collections.Counter(), [], []
    had = set()
    for q in a:
        y = tuple(round(v * 2) for v in q[3])
        if y in had:                                            # the same place, found by another process
            continue
        had.add(y)
        z = tuple(round(v / 25) for v in q[3])
        k[z] += 1
        near.append(q)
        if k[z] <= 6 and len(o) < 160:
            o.append(q)
    return o


def walk(cam, a, b, low):
    """Polls a..b from the state that is loaded. -> [(R poll, pattern, place)]"""
    v = []
    for q in range(a, b + 1):
        if q > low:
            p = w.plain.read(LK + 0x0C, 12)
            if p not in seen:
                v.append((q, {k: c for k, c in cam.items() if k < q}, p))
        w.go(q, cam.get(q, 0))
    return v


def change(cam, m, r0):
    """One to three small changes after poll m: a C button one poll earlier or later, one R poll switched, rarely a new C button"""
    c = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 2, 3))):
        z, cs = rng.random(), [q for q in c if q > m and c[q] & 15]
        if z < .4 and cs:
            q = rng.choice(cs)
            b = c[q] & 15
            c[q] &= ~15
            d = max(m + 1, q + rng.choice((-2, -1, 1, 2)))
            c[d] = c.get(d, 0) & RB | b
        elif z < .9:
            q = rng.randint(m + 1, r0 + 1)
            c[q] = c.get(q, 0) ^ RB
        else:
            q = rng.randint(m + 1, r0)
            c[q] = c.get(q, 0) & RB | rng.choice((4, 2, 1, 8))
    return {q: b for q, b in c.items() if b}


def guess(p):
    """Expected score at a camera place from the drawn hot spots near it"""
    d2 = ((C - np.array(struct.unpack(">3f", p))) ** 2).sum(1)
    return float((V * np.exp(-d2 / 200)).max())


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, "mean score", {k: round(G["s", k] / max(1, G["n", k]), 4) for k in ("random", "hot")}, "expected score per second by branch depth", {k: (round(v[2] / max(v[1], 1), 3), v[0]) for k, v in sorted(M.items())}, "hot spots", len(pool), [(round(q[0], 3), [round(v) for v in q[3]]) for q in pool[:3]], flush=True)
    if time.time() - read > 40:
        read, pool = time.time(), reread()
        if near:
            C, V = np.array([q[3] for q in near[:3000]]), np.array([q[0] for q in near[:3000]])
    t, v, kind = time.time(), [], "random"
    if len(pool) < 8 or rng.random() < .04:
        cam = H.pulses(rng, H.presses(rng, HEAD + 2, 2286, rng.randint(0, 9), (4, 2, 1, 1, 2)), HEAD + 2, 2284, rng.randint(0, 4))
        w.head()
        v = walk(cam, HEAD + 1, 2288, HEAD + 11)
    else:
        kind = "hot"
        s, r0, cam, P = max(rng.sample(pool, min(4, len(pool))), key=lambda q: q[0])
        dm = rng.choice((3, 5, 5, 8, 8, 12, 17))
        m, t1, n1 = max(HEAD + 4, r0 - dm), time.time(), len(seen)
        w.head()
        walk(cam, HEAD + 1, m, 9999)
        st = w.g.t.save()
        for _ in range(30):
            w.g.t.load(st)
            q = walk(change(cam, m, r0), m + 1, min(r0 + 2, 2288), max(r0 - 3, HEAD + 11))
            n["walked"] += len(q)
            v += [a for a in q if guess(a[2]) > .003]
    v = list({a[2]: a for a in v}.values())[:128]
    if kind == "hot":
        M[dm][0] += len(v)
        M[dm][1] += time.time() - t
        M[dm][2] += sum(guess(a[2]) for a in v)
    seen.update(a[2] for a in v)
    lap["walk"] += time.time() - t
    if not v:
        continue
    t, u, fbs = time.time(), [], []
    for a, s in zip(v, r.many([a[2] for a in v])):
        n["pictures"] += 1
        h = hash(s[A:B])
        if h in seen or len(set(s[A:B][::2])) < 6:
            n["old or empty"] += 1
            continue
        seen.add(h)
        g = score(s[A:B])
        G["s", kind] += g
        G["n", kind] += 1
        if g > .008:
            hotf.write(json.dumps([round(g, 4), a[0], {str(i): b for i, b in a[1].items()}, struct.unpack(">3f", a[2])]) + "\n")
        fbs.append(bytes(640 * H.ROW0) + s + bytes(L.FBN - 640 * H.ROW1))
        u.append(a)
    hotf.flush()
    lap["draw"] += time.time() - t
    if not u:
        continue
    t, by = time.time(), collections.defaultdict(list)
    for h in L.cells(E, sid, fbs, ends, 1):
        by[h[1]].append(h)
    n["cells"] += len(fbs) * len(ends)
    for j, hs in by.items():
        q, cam2, p = u[j]
        es, z = sorted({h[2] for h in hs}), collections.defaultdict(collections.Counter)
        for h in L.cells(E, allid, [fbs[j]], es, 1):
            z[h[2]][f"{h[7]:08x}", L.stars(h[5:])[1], h[4]] += 1
        hit = [[hex(e), *k, round(c / len(allid), 2), round(W[e], 4)] for e in es for k, c in z[e].most_common(2)]
        pot = sum(h[4] * h[5] for h in hit)
        n["PLACES"] += 1
        out.write(json.dumps(dict(pic=H.pic(fbs[j]), head=H.TAG, r0=q, cam={str(a): b for a, b in cam2.items()}, P=p.hex(), pot=pot, hits=hit, kind=kind)) + "\n")
        out.flush()
        print("PLACE", kind, H.pic(fbs[j]), "pot %.1e" % pot, hit[:3], "GOOD" if any(int(h[1], 16) & 0x200 and h[2] < 50 for h in hit) else "", flush=True)
    lap["offline"] += time.time() - t
print("RESULT", H.TAG, seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
