"""S-12: copy of rf_equiv.py for the 64-star pictures a702f24a and 6859f5c9 (hit with every common state): neighbours that hit at SEVERAL list ends, because the settings differ by 8 and 16 bytes there. rf_equiv: other C-press timings that give a picture with the same good place: same picture, other sound history. SEARCH ONLY (states, RAM writes for drawing, L2).
    python scripts/rf_equiv.py <seconds> <seed> <pictures, comma separated>     reads runs/rf/cams.*.jsonl, writes runs/rf/cams.<seed>.jsonl (every camera whose picture is fast at the wanted end or at any seen end)"""
import collections, glob, json, os, random, struct, sys, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
import rf_render as Q
from rf_render import KINDS, LK, ROW0, ROW1
D, BASE = L.P.ROOT / "runs/rf", L.F.BASE
secs, seed, want = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(",")
t0, rng, w, E = time.time(), random.Random(seed), L.World(), L.Eval()
E.ev.add(*L.P_first())
R = Q.rows(0); rng.shuffle(R); r = None
for q in R[:12]:
    t = q["tail"]; w.m.load(w.tail_state(t, len(t) - 14)); w.m.movie(w.inputs(t) + [L.R] * 300); w.m.dma_log(True)
    for _ in range(60):
        if any(x[4] for x in w.m.dma_log(True)): break
        w.m.frame()
    if w.m.polls > L.HEAD + len(t) + 10: continue
    r = Q.Render(w, t, w.m.polls - 5)
    if Q.pic(r.many([r.P0] * 2)[1]) == q["pic"]: break
ids = {E.load((D / "jstates" / f"{k}.z").read_bytes()): k for k in ("fb9e3bf135", "487328e6a1", "a121c84c5f", "2813114473")}
ends = list(range(0x1D1D80, 0x1D1F40, 8))
SRC, pos, had, PH, n, say, best = [], {}, set(), {}, collections.Counter(), 0, {}


GOODC = []


def sync():
    if not SRC:
        for g in glob.glob("runs/fast/pics.*.jsonl"):
            for l in open(g):
                if l[9:17] in ("a702f24a", "6859f5c9"):
                    j = json.loads(l); SRC.append((j["r0"], {int(a): b for a, b in j["cam"].items()}, j["pic"]))
        for g in glob.glob("runs/ac/cams.*.jsonl"):
            for l in open(g):
                j = json.loads(l); SRC.append((j["r0"], {int(a): b for a, b in j["cam"].items()}, j["src"]))
    for g in glob.glob(str(D / "multi.*.jsonl")):
        with open(g, "rb") as h:
            h.seek(pos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                pos[g] = pos.get(g, 0) + len(l); j = json.loads(l); c = {int(a): b for a, b in j["cam"].items()}
                had.add((j["r0"], str(sorted(c.items()))))
                SRC.extend([(j["r0"], c, j["root"])] * (1 if len(j["at"]) < 2 else 12 * (len(j["at"]) - 1)))


def mutate(cam):
    c = dict(cam)
    for _ in range(rng.choice((1, 1, 1, 2, 2, 3))):
        z, k = rng.random(), rng.choice(sorted(c)) if c else None
        if k and z < .5: v = c.pop(k); c[min(2235, max(2192, k + rng.choice((-3, -2, -1, 1, 2, 3))))] = v
        elif k and z < .6: c.pop(k)
        elif k and z < .65: c[k] = rng.choice((1, 2, 4))
        else: c.setdefault(rng.randint(2192, 2234), rng.choice((1, 2, 4, 4, 4, 8)))
    return c


out = open(D / f"multi.{seed}.jsonl", "a"); g = w.g
pl = dict(R[0]["plan"]); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
while time.time() - t0 < secs:
    if time.time() - say > 30:
        say = time.time(); sync(); print(round(say - t0), dict(n), "sources", len(SRC), flush=True)
    r0, cam, root = rng.choice(SRC); cam = mutate(cam) if rng.random() < .95 else dict(cam)
    lo, hi = max(2212, r0 - 3), min(2236, r0 + 3)
    try:
        g.t.load(g.s); g.start = len(g.t.log); w.leg(pl, 9999, cam, BASE, lo - 1); v = []
        for q in range(lo, hi + 1):
            v.append((q, {k: c for k, c in cam.items() if k < q}, w.plain.read(LK + 0x0C, 12)))
            if q < hi: w.leg(pl, 9999, cam, q - 1, q)
    except RuntimeError: n["failed"] += 1; continue
    n["walks"] += 1
    todo = list({y[2]: y for y in v if y[2] not in PH}.values())
    for y, s in zip(todo, r.many([y[2] for y in todo]) if todo else []):
        fb = bytes(640 * ROW0) + s + bytes(L.FBN - 640 * ROW1); k = Q.pic(s); n["drawn"] += 1
        hs = sorted({(hex(h[2]), ids[h[0]], f"{h[7]:08x}", L.stars(h[5:])[1]) for h in L.cells(E, list(ids), [fb], ends, 1)})
        hs = [h for h in hs if int(h[2], 16) & 0xA0 and int(h[2], 16) & 0x200 and h[3] <= 64]
        PH[y[2]] = (k, hs); n["good pictures"] += bool(hs)
        if hs and k not in best:
            best[k] = zlib.compress(fb, 9).hex(); at = sorted({h[0] for h in hs}); n["pictures with %d ends" % len(at)] += 1; print("GOOD" if len(at) < 2 else "MULTI", k, at, sorted({h[2] for h in hs}), len(hs), flush=True)
    for q, c, P in v:
        k, hs = PH[P]; key = (q, str(sorted(c.items())))
        if hs and key not in had:
            had.add(key); n["cameras"] += 1
            out.write(json.dumps(dict(pic=k, fam=KINDS[0], r0=q, cam={str(a): b for a, b in sorted(c.items())}, root=root, at=sorted({h[0] for h in hs}), ends=hs, fb=best[k])) + "\n"); out.flush()
print("RESULT", dict(n), flush=True)
