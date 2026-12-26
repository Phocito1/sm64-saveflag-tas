"""S-12: search for pictures with FAST flags (door or key 2, moat, under 50 stars). SEARCH ONLY: save states and RAM writes (L2). Camera walks (C buttons, short R holds; exact, rf_t2.py) -> the picture is drawn for one template
movement per kind (rf_render.py) -> offline test with the RSP states and list ends that were really seen in one setting behind the new head (runs/rf/joint).
    python scripts/rf_draw.py <seconds> <seed> [setting ii8] [kinds 0,1,2,3] [share of near walks .3]     -> runs/rf/fplaces.<seed>.jsonl, runs/rf/pool.<seed>.jsonl"""
import collections, glob, json, os, random, struct, sys, time, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import numpy as np
import fast_lib as L
import rf_render as Q
from rf_render import KINDS, LK, ROW0, ROW1
D, BASE = L.P.ROOT / "runs/rf", L.F.BASE
secs, seed = float(sys.argv[1]), int(sys.argv[2])
setting = sys.argv[3] if len(sys.argv) > 3 else "ii8"
kinds = [int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "0,1,2").split(",")]
SHARE = float(sys.argv[5]) if len(sys.argv) > 5 else .3
t0, rng, w, E = time.time(), random.Random(seed), L.World(), L.Eval()
E.ev.add(*L.P_first())
R0, R1, HEADTAG = 2208, 2236, "2.6"
BITS = np.array([bin(v & 0x7F).count("1") for v in range(256)])


def score(s):
    """Share of the 4-byte places whose following bytes would be a fast save block (as S-08's xh_fast.score)"""
    b = np.frombuffer(s, "u1")
    c = np.concatenate([[0], np.cumsum(BITS[b])])
    i = np.arange(0, len(b) - 32, 4)
    return float(((b[i + 3] & 0xA0 > 0) & (b[i + 2] & 2 > 0) & (c[i + 29] - c[i + 4] + BITS[b[i]] < 50)).mean())


class T:
    pass


TP = []
for k in kinds:
    R = Q.rows(k); rng.shuffle(R)
    for q in R[:8]:
        t = q["tail"]
        w.m.load(w.tail_state(t, len(t) - 14)); w.m.movie(w.inputs(t) + [L.R] * 300); w.m.dma_log(True)
        for _ in range(120):
            if any(x[4] for x in w.m.dma_log(True)): break
            w.m.frame()
        d = w.m.polls
        if d > L.HEAD + len(t) + 10: print('no derail', q['pic'], len(t), d, flush=True); continue
        r = Q.Render(w, t, d - (5 if k == 0 else 3))
        own = [Q.pic(s) for s in r.many([r.P0] * 2)]
        print('try', k, q['pic'], own, d - L.HEAD, len(t), flush=True)
        if own[1] == q["pic"]:
            x = T(); x.k, x.r, x.st, x.q, x.top = k, r, w.m.save(), q, q["plan"]["p"]; TP.append(x)
            print("template", KINDS[k], q["pic"], "poll", d - (5 if k == 0 else 3), flush=True)
            break
print("templates", len(TP), flush=True)
for x in TP:                                                 # again after the others were loaded
    w.m.load(x.st); w.m.d.n64_movie(x.r.arr, len(x.r.arr))
    print("check", x.q["pic"], [Q.pic(s) for s in x.r.many([x.r.P0] * 2)], flush=True)

ST, EN, IDS, loaded, WT = {}, {}, {}, 0, {}
ST3, CELL = [], {}                                      # kinds 2 and 3 draw the same picture: kind 2 stands for both. CELL: (kind, camera cell) -> [drawn, new]


def sounds():
    """most common states and list ends of every kind in this setting; a state is used once it has 10 % of the sounds (at most 3), or all of the first two"""
    global loaded
    loaded = time.time()
    allE = collections.Counter()
    for x in TP:
        S, X = collections.Counter(), collections.Counter()
        for g in glob.glob(str(D / f"joint/{HEADTAG}.{setting}.{KINDS[x.k]}.*.jsonl")):
            for l in open(g):
                if l.endswith("\n"):
                    s = json.loads(l)["s"]
                    for e, k, _ in s:
                        if e < 0x1D4000: S[k] += 1 / len(s); X[e] += 1 / len(s)
        allE.update(X)
        ST[x.k] = [(k, v / sum(S.values())) for k, v in S.most_common(40)]
        EN[x.k] = {e: v / sum(X.values()) for e, v in X.items()}
    S = collections.Counter(k for g in glob.glob(str(D / f"joint/{HEADTAG}.{setting}.{KINDS[3]}.*.jsonl")) for l in open(g) if l.endswith("\n") for e, k, _ in json.loads(l)["s"] if e < 0x1D4000)
    ST3[:] = [(k, v / sum(S.values())) for k, v in S.most_common(12)]
    for k, _ in ST3:
        if k not in IDS: IDS[k] = E.load((D / "jstates" / f"{k}.z").read_bytes())
    tot = sum(allE.values()) or 1
    for x in TP:
        if sum(EN[x.k].values()) == 0: EN[x.k] = {e: v / tot for e, v in allE.items()}
        for k, _ in ST[x.k]:
            if k not in IDS: IDS[k] = E.load((D / "jstates" / f"{k}.z").read_bytes())


sounds()
print({KINDS[x.k]: ([(k[:4], round(v, 3)) for k, v in ST[x.k][:4]], len(EN[x.k])) for x in TP}, flush=True)
NEAR = []
for g in glob.glob("runs/fast/pics.*.jsonl"):
    for l in open(g):
        if l[9:17] in ("b8ef2c8e", "3e0aa760", "4c258c34", "0afce67a", "5de016f1", "8e70c4b1"):
            j = json.loads(l); NEAR.append((j["r0"], {int(a): b for a, b in j["cam"].items()}))
print("near", len(NEAR), flush=True)
out, poolf = open(D / f"fplaces.{seed}.jsonl", "a"), open(D / f"pool.{seed}.jsonl", "a")
n, lap, seen, say, pop, pooled, fpos = collections.Counter(), collections.Counter(), set(), 0, [], 0, {}


def sync():
    """good patterns and places of the other processes"""
    global pooled
    pooled = time.time()
    for g in glob.glob(str(D / "pool.*.jsonl")) + glob.glob(str(D / "fplaces.*.jsonl")):
        with open(g, "rb") as h:
            h.seek(fpos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                fpos[g] = fpos.get(g, 0) + len(l); j = json.loads(l)
                if isinstance(j, dict): NEAR.append((j["r0"], {int(a): b for a, b in j["cam"].items()}))
                else: pop.append((j[0], j[1], {int(a): b for a, b in j[2].items()}))
    pop.sort(key=lambda p: -p[0])
    k, o = collections.Counter(), []
    for p in pop:
        k[round(p[0], 3)] += 1
        if k[round(p[0], 3)] <= 4 and len(o) < 200: o.append(p)
    pop[:] = o


def cams():
    c, q = {}, 2192 + rng.randint(0, 7)
    while q < R1:
        if rng.random() < .8: c[q] = rng.choice((1, 2, 1, 2, 1, 2, 4))
        q += rng.randint(2, 9)
    if rng.random() < .5:
        for _ in range(rng.randint(1, 2)):
            q = rng.randint(2194, R1 - 2)
            for i in range(q, min(R1, q + rng.choice((1, 2, 3, 5, 8)))): c[i] = c.get(i, 0) | 0x10
    return c


def mutate(cam):
    c = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 3))):
        z, k = rng.random(), rng.choice(sorted(c)) if c else None
        if k and z < .5: v = c.pop(k); c[min(R1 - 1, max(2192, k + rng.choice((-3, -2, -1, 1, 2, 3))))] = v
        elif k and z < .62: c.pop(k)
        elif k and z < .72: c[k] = rng.choice((1, 2, 4))
        else: c.setdefault(rng.randint(2192, R1 - 1), rng.choice((1, 2, 1, 2, 4, 0x10)))
    return c


def walk():
    g, v, z = w.g, [], rng.random()
    if z < SHARE and NEAR: r0, cam = rng.choice(NEAR[5:] if len(NEAR) > 5 and rng.random() < .85 else NEAR); mode = "near"
    elif z < SHARE + .04 and len(pop) > 40: _, r0, cam = max(rng.sample(pop, 5), key=lambda p: p[0]); mode = "bred"
    else: r0, cam, mode = None, cams(), "random"
    n[mode + " walks"] += 1
    x = TP[0].q["plan"]; pl = dict(x); pl["signs"] = {int(k): s for k, s in pl["signs"].items()}
    lo, hi = (R0, R1) if r0 is None else (max(R0, r0 - 4), min(R1, r0 + 4))
    split = lo - 2 if r0 is None else 2200
    if r0 is not None: cam = mutate(cam)
    g.t.load(g.s); g.start = len(g.t.log)
    w.leg(pl, 9999, cam, BASE, split)
    st, start = g.t.save(), g.start
    for b in range(8 if r0 is None else 3):
        c2 = {k: u for k, u in cam.items() if k <= split}
        c2.update({k: u for k, u in (cam if b == 0 else cams() if r0 is None else mutate(cam)).items() if k > split})
        g.t.load(st); g.start = start
        w.leg(pl, 9999, c2, split, lo - 1)
        for q in range(lo, hi + 1):
            P = w.plain.read(LK + 0x0C, 12)
            if P not in seen:
                seen.add(P); v.append((q, {k: u for k, u in c2.items() if k < q}, P))
            if q < hi: w.leg(pl, 9999, c2, q - 1, q)
    return v, mode


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time(); print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, "best", [round(p[0], 3) for p in pop[:3]], "near list", len(NEAR), flush=True)
    if time.time() - pooled > 45: sync()
    if time.time() - loaded > 300: sounds()
    t = time.time()
    try: v, mode = walk()
    except RuntimeError: n["walk failed"] += 1; continue
    lap["walk"] += time.time() - t
    for x in TP:
        t = time.time()
        u = []
        for y in v:
            c = (x.k,) + tuple(int(a // 300) for a in struct.unpack(">3f", y[2])); z = CELL.setdefault(c, [0, 0])
            if y[0] <= x.top and (z[0] < 6 or z[1] > .25 * z[0] or rng.random() < .05): u.append(y)
            else: n["cell skipped"] += 1
        if not u: continue
        w.m.load(x.st); w.m.d.n64_movie(x.r.arr, len(x.r.arr))
        ss = Q.quick(x.r, [y[2] for y in u])
        lap["draw"] += time.time() - t; t = time.time()
        a, fbs = [], []
        for y, s in zip(u, ss):
            n["pictures"] += 1; h = hash(s); z = CELL[(x.k,) + tuple(int(a // 300) for a in struct.unpack(">3f", y[2]))]; z[0] += 1; z[1] += h not in seen
            if h in seen: n["old"] += 1; continue
            seen.add(h); g = score(s); n["score e-6 " + mode] += round(g * 1e6); n["n " + mode] += 1
            if g > .01: poolf.write(json.dumps([round(g, 4), y[0], {str(i): b for i, b in y[1].items()}]) + "\n")
            if g > 0: a.append((y, g)); fbs.append(bytes(640 * ROW0) + s + bytes(L.FBN - 640 * ROW1))
        poolf.flush(); n["can be fast"] += len(a)
        sts = [IDS[k] for i, (k, p) in enumerate(ST[x.k][:{0: 4, 1: 2, 2: 2}[x.k]])] + ([IDS[ST3[0][0]]] if x.k == 2 and ST3 else [])
        if x.k == 0: sts = [IDS[k] for k in ("fb9e3bf135", "487328e6a1") if k in IDS]      # one state per class: a121 acts like fb9e, 2813 like 4873
        if a and sts:
            ends = sorted(set(EN[x.k]) | (set(range(0x1D1C10, 0x1D1C40, 8)) if x.k == 0 else set()));       # all seen ends, also rare ones: 0x1D1C10 to 38 come in 40 % of the variants of some cameras with late C-down at 55, 58
            by = collections.defaultdict(set); n["cells"] += len(sts) * len(ends) * len(a)
            for h in L.cells(E, sts, fbs, ends, 1):
                s = L.stars(h[5:])[1]; n["key places"] += 1
                if h[7] & 0xA0 and s < 50: by[h[1]].add(h[2])
            for j, es in by.items():
                y, g = a[j]; name = {IDS[k]: (k, p) for k, p in list(ST[x.k]) + (ST3 if x.k == 2 else [])}; hits = []
                for h in L.cells(E, list(name), [fbs[j]], sorted(es), 1):
                    s = L.stars(h[5:])[1]
                    if h[7] & 0xA0 and s < 50: hits.append([hex(h[2]), name[h[0]][0], f"{h[7]:08x}", s, h[4], round(name[h[0]][1], 4), round(EN[x.k].get(h[2], 0), 5)])
                pot = sum(h[5] * h[6] for h in hits); drained = any(int(h[2], 16) & 0x200 for h in hits); n["FAST PLACES" if drained else "FEW STARS, FULL MOAT"] += 1
                r = dict(pic=Q.pic(ss[0][:0] + fbs[j][640 * ROW0:640 * ROW1]), fam=KINDS[x.k], r0=y[0], cam={str(i): b for i, b in y[1].items()}, P=y[2].hex(), pot=pot, mode=mode, hits=hits, fb=zlib.compress(fbs[j], 9).hex())
                out.write(json.dumps(r) + "\n"); out.flush()
                print("FAST" if drained else "WET", r["pic"], KINDS[x.k], "pot %.1e" % pot, mode, hits[:3], len(hits), flush=True)
        lap["offline"] += time.time() - t
print("RESULT", seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)




