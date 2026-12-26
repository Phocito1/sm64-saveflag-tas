"""S-18, SEARCH ONLY (states and RAM writes for drawing, offline RSP model, L2). Aimed search for camera places: the address of a full RESAMPLE (entries 0x87c to 0x890) is a SUM OF FOUR PIXELS and does not depend on the sound state:
(p4 p6) + (T1 T2) with T at the segment slot chosen by the red/green of p4. So the colour steps still missing can be counted at EVERY list end of a drawn picture without the RSP model, and the camera is walked to make them 0 at the COMMON ends.
Drawing and camera arithmetic are those of S-12 / S-19 (rf_render.py, sr_cam.py, read only). Movement kind of console_run_3.
    python scripts/sv_guide.py <seconds> <seed>      -> runs/sv/places.<seed>.jsonl"""
import math, random, struct, sys, time, hashlib
from sv_lib import *
from sv_t13 import ENDS, I0, famrows, famfb
from sv_t14 import ev2
import rf_render as Q
from sr_cam import Cam
secs, seed = float(sys.argv[1]), int(sys.argv[2]); rng, w, E = random.Random(seed), L.World(), evaluator(); S, X, J = cmsounds(); NS = sum(S.values())
PE = np.array([X.get(int(e), 0) / NS for e in ENDS]); PE = (PE + np.convolve(np.pad(PE, 2, "edge"), np.ones(5) / 5, "valid")) / 2      # a little smoothing: 5,307 sounds only
STS = {state(E, k): k for k, _ in S.most_common(30)}; PS = {i: S[k] / NS for i, k in STS.items()}
RW = Q.rows(0); rng.shuffle(RW); r = None
for q in RW[:16]:
    t = q["tail"]; w.m.load(w.tail_state(t, len(t) - 14)); w.m.movie(w.inputs(t) + [L.R] * 300); w.m.dma_log(True)
    for _ in range(60):
        if any(x[4] for x in w.m.dma_log(True)): break
        w.m.frame()
    if w.m.polls > L.HEAD + len(t) + 10: continue
    r = Q.Render(w, t, w.m.polls - 5)
    if Q.pic(r.many([r.P0] * 2)[1]) == q["pic"]: break
else: raise SystemExit("no template")
w.m.dma_log(False); cm = Cam(); print("template", q["pic"], "states", len(STS), "weight", round(sum(PS.values()), 3), flush=True)
full158 = lambda s: bytes(640 * Q.ROW0) + s + bytes(L.FBN - 640 * Q.ROW0 - len(s))
HOK = np.zeros(4096, bool); HOK[[0x87c, 0x880, 0x884]] = True


def low(v, g, b):
    """colour steps from the pixel sum v (16 bits) to red+green(+blue) of the target: green sum g mod 32 with red, blue sum b"""
    return v


def cells(fb):
    """(cost in colour steps, end index, kind) for every end whose handler fits. kind 0: the address itself must be 0x32D588..58F; kind 1: output pixel ends in 3, the last byte comes from the sound samples"""
    P = np.frombuffer(fb, ">u2").astype(np.int64); w0, p4, p6 = P[I0], P[I0 + 2], P[I0 + 3]; h = P[I0 + (0xc90 >> 1) + (w0 >> 8 & 127)] & 0xffc; k = np.nonzero(HOK[h])[0]
    if not len(k): return []
    o = ((0xfa0 + 4 * (p4[k] >> 8)) & 0xfff) >> 1; a, b = P[I0[k] + o], P[I0[k] + o + 1]; hi, lo = p4[k] + a, p6[k] + b; cnt, out = P[I0[k] + 0x7f2], P[I0[k] + 0x7f1] & 15
    d = (hi & 255) - 0x32 + (lo >> 16); d = (d + 128) % 256 - 128; g = np.rint(d / 64); c1 = np.abs(g) + np.abs(d - 64 * g) / 2
    e = ((lo & 0xffff) - 0xD58A + 0x8000) % 0x10000 - 0x8000; rr = np.rint(e / 0x800); e = e - 0x800 * rr; gg = np.rint(e / 0x40); bb = e - 0x40 * gg; k3 = (out == 3) & (cnt < 0x8000); e3 = ((lo & 0xffff) - 0xD580 + 0x8000) % 0x10000 - 0x8000; r3 = np.rint(e3 / 0x800); c2 = np.where(k3, np.abs(r3) + np.maximum(0, np.abs(e3 - 0x800 * r3 + .5) - 128) / 64, np.abs(rr) + np.abs(gg) + np.maximum(0, np.abs(bb) - 2) / 2)
    bad = (cnt < 0x8000) & (out < 5) & ~k3 & (cnt > 0x200)
    return [(float(c1[i] + c2[i]), int(k[i]), int(k3[i]), (int(k[i]), int(hi[i]), int(lo[i]))) for i in range(len(k)) if not bad[i]]


def fits(x):
    b4, b12, b20, b28 = (x[j] >> 24 for j in (10, 12, 14, 16)); a, n = x[3], x[4]
    if x[5] or n not in (8, 32): return None
    if a == 0x32D588 and b4: return "A"
    if n == 32 and a == 0x32D580 and not b4 and b12 and not b28: return "a"
    if n == 32 and a == 0x32D578 and not b4 and not b12 and b20: return "M"
    if n == 32 and a == 0x32D570 and not b12 and not b20 and b28: return "m"


def test(fb, ends):
    """hits of a picture at the given ends over all states: [(end, target, share of states)]"""
    rr, _ = ev2(E, list(STS), [fb], ends, 1, 0x32D560, 0x32D5A0, 120000); H = collections.defaultdict(float)
    for x in rr.tolist():
        t = fits(x)
        if t: H[x[2], t] += PS[x[0]]
    return [(e, t, round(v, 4)) for (e, t), v in H.items()]


def mutate(cam):
    c = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 2, 3))):
        z, ks = rng.random(), sorted(c); k = rng.choice(ks) if ks else None
        if k and z < .5: v = c.pop(k); c[min(2235, max(2192, k + rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))))] = v
        elif z < .8:
            a = rng.randint(2192, 2232); b = a + rng.randint(1, 5)
            if a not in c and b not in c: v = rng.choice((1, 2)); c[a], c[b] = v, 3 - v
        elif k and z < .88: c.pop(k)
        else: c.setdefault(rng.randint(2192, 2234), rng.choice((1, 2)))
    return c


def rcam():
    c = {}
    for _ in range(rng.randint(2, 12)): c[rng.randint(2192, 2232)] = rng.choice((1, 2))
    return c


bank = [({int(a): b for a, b in q["cam"].items()}, q["r0"]) for q in RW if all(b in (1, 2) for b in q["cam"].values())]; out = open(D / f"places.{seed}.jsonl", "a"); t0 = time.time(); say = t0; SAME = 0; n = collections.Counter(); LE, SEEN, got, PL, fpos = {}, set(), set(), collections.Counter(), {}; CELL, VIS = collections.Counter(), collections.Counter(); dist = math.dist


def place(c, q0): return cm.at(c, q0)


def score(p): return PE[p["k"]] ** .8 / (1.5 + p["cost"]) ** 2.2 / (1 + VIS[p["pix"]] / 250) / (1 + VIS[p["k"]] / 3000) ** .5 / (1 + p["n"] / 60) * (1 + 40 * p["up"] / (p["n"] + 20)) / (1 + PL[int(ENDS[p["k"]])]) ** .7


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time(); LE = dict(sorted(LE.items(), key=lambda kv: -score(kv[1]))[:2500])
        for g in glob.glob(str(D / "places.*.jsonl")):
            with open(g, "rb") as f:
                f.seek(fpos.get(g, 0))
                for l in f:
                    if not l.endswith(b"\n"): break
                    fpos[g] = fpos.get(g, 0) + len(l)
                    for e, _, _ in json.loads(l)["hits"]: PL[e] += 1
        print(round(say - t0), dict(n), "top", [(hex(int(ENDS[p["k"]]))[-4:], round(p["cost"], 1), p["n"], p["kind"]) for p in list(LE.values())[:6]], "places at", len(PL), flush=True)
    u = []
    if len(LE) < 200 or rng.random() < .12:
        p = None
        for _ in range(200):
            c, q0 = rng.choice(bank) if rng.random() < .4 else (rcam(), rng.randint(2212, 2236))
            if rng.random() < .7: c = mutate(c)
            c = {k: v for k, v in c.items() if k < q0}; P = place(c, q0)
            if P and P not in SEEN: SEEN.add(P); u.append((q0, c, P))
            if len(u) >= 24: break
    else:
        ks = sorted(LE, key=lambda k: -score(LE[k]))[:50]; p = LE[ks[min(len(ks) - 1, int(rng.expovariate(1 / 8)))]]; far = rng.choice((15, 40, 80, 150))
        for _ in range(400):
            c = mutate(p["cam"]); q0 = min(2236, max(2206, p["r0"] + rng.choice((0, 0, 0, 0, -1, 1, -2, 2)))); c = {k: v for k, v in c.items() if k < q0}
            if any(c.get(k - 1) == b for k, b in c.items()): continue
            P = place(c, q0)
            if P and P not in SEEN and dist(P, p["P"]) < far: SEEN.add(P); u.append((q0, c, P))
            if len(u) >= 24: break
        p["n"] += max(len(u), 4); VIS[p["pix"]] += max(len(u), 4); VIS[p["k"]] += len(u)
    if not u: n["empty"] += 1; continue
    S1 = Q.quick(r, [struct.pack(">3f", *y[2]) for y in u]); n["pictures"] += len(u); SAME = SAME + 1 if len(set(S1)) == 1 and len(u) > 3 else 0
    if SAME > 5: raise SystemExit("drawing stopped")
    for y, s in zip(u, S1):
        fb = full158(s)
        for cost, k, kind, pix in cells(fb):
            n["cells"] += 1
            if PE[k] < .0015 or cost > 30: continue
            if p and k == p["k"] and cost < p["cost"]: p["up"] += 1
            key = (y[2], k)
            if key not in LE and CELL[pix] < 6: CELL[pix] += 1; LE[key] = dict(cam=y[1], r0=y[0], P=y[2], k=k, cost=cost, kind=kind, n=0, up=0, pix=pix)
            if cost < 2:
                n["near 0"] += 1; H = test(fb, [int(ENDS[k])])
                if H and y[2] not in got:
                    got.add(y[2]); s2 = r.many([struct.pack(">3f", *y[2])] * 2)[1]; f2 = full158(s2); H = test(f2, [int(e) for e in ENDS]); n["PLACE" if H else "lost on second drawing"] += 1
                    if H:
                        pot = sum(PE[(e - 0x1D1A90) // 8] * v for e, _, v in H); n["PLACE " + H[0][1]] += 1
                        out.write(json.dumps(dict(pic=Q.pic(s2), r0=y[0], cam={str(a): b for a, b in sorted(y[1].items())}, hits=H, pot=round(pot, 5), fam=Q.KINDS[0], fb=zlib.compress(f2, 9).hex())) + "\n"); out.flush()
                        if pot > .004: print("PLACE", Q.pic(s2), "pot %.4f" % pot, [(hex(e)[-4:], t, v) for e, t, v in H], flush=True)
print("RESULT", seed, dict(n), flush=True)
