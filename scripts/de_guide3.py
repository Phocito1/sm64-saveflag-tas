"""S-13 copy made by de_mkguide.py, see there. S-11, guided search. Finding: the address of a junk write is a smooth function of about 30 pixels (one brightness step in one pixel moves it by 0x10 to 0xB0). So: take pictures whose write lands in the right 64 KB,
draw pictures from camera places a few units away that real C-button presses reach, keep the closest, repeat.  SEARCH ONLY (states and RAM writes for drawing, offline RSP model; L2).
    python scripts/ss_guide.py seeds <seconds> <threads> <ii8|rr>          stored pictures -> runs/ss/seeds.<set>.jsonl
    python scripts/ss_guide.py run <seconds> <seed> <threads> <ii8|rr>     -> runs/ss/live.g<seed>.jsonl (same form as ss_live2.py, read by ss_steer.py), strips.<9000+seed>.*"""
import collections, ctypes as C, glob, json, math, os, pickle, random, sys, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import sh_lib                                               # first: it patches the setup that fast_lib reads
import ss_scan as SS
from ss_scan import L, O
import numpy as np, faulthandler
A, B, TG = 160, 208, 0x32D578; OD = O.parent / "de"
def dewrites(E, ids, fbs, ends, th, lo=0x328000, hi=0x332000, mx=60000):
    o = (C.c_uint32 * (8 * mx))(); n = E.d.de_writes((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), 500, 30000, lo, hi, o, mx, th)
    return [tuple(o[8 * i:8 * i + 8]) for i in range(min(n, mx))]
def dark(x):
    """(D, target address) of the better layout"""
    v = x[7]
    if v == 0xFFFFFFFF: return 512, 0x32D578
    a, b, c, d = v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255
    return min((a + b + 40 * (not c), 0x32D578), (b + c + 40 * (not d) + 12, 0x32D570))
def evaluator():
    L.P.DLL = "external/ss_de/de_eval3.dll"; E = L.Eval.__new__(L.Eval); E.ev = L.P.Eval(); E.d = E.ev.d; E.ev.add(*L.P_first()); return E
def writes(E, ids, fbs, ends, th, lo=0x320000, hi=0x334000, mx=60000):
    o = (C.c_uint32 * (8 * mx))(); n = E.d.ss_writes((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), 500, 30000, lo, hi, o, mx, th)
    return [tuple(o[8 * i:8 * i + 8]) for i in range(min(n, mx))]
def pairs(E, band, lim, most=60):
    """[(state id, name, {end: weight})]"""
    X, S, N = collections.Counter(), collections.Counter(), 0
    if band == "rr":
        from sh_scan import merged; import sh_lib as H; S, X, _ = merged(); X = {e: p for e, p in X.items() if e > 0x1D4000}; D = H.D
    else:
        D = O
        for g in glob.glob(str(O / "j8.*.jsonl")) + glob.glob(str(O / "st8.*.jsonl")):
            for l in open(g):
                if l.endswith("\n"):
                    for x in json.loads(l)["s"]: X[x[0]] += 1; S[x[1]] += 1; N += 1
        X, S = {k: v / N for k, v in X.items()}, {k: v / N for k, v in S.items()}
    out = []
    for k in sorted(S, key=S.get, reverse=True)[:most]:
        en = {e: p * S[k] for e, p in X.items() if p * S[k] >= lim}
        if en: out.append((E.load((D / "jstates" / f"{k}.z").read_bytes()), k, en))
    return out, S, X
def full(x): return bytes(640 * A) + x + bytes(L.FBN - 640 * A - len(x))
def seeds(secs, th, band):
    E = evaluator(); PR, S, X = pairs(E, band, 1e-3); t0, n = time.time(), collections.Counter(); out = open(O / f"seeds.{band}.jsonl", "a"); say = 0
    print("pairs", sum(len(p[2]) for p in PR), "covered", round(sum(sum(p[2].values()) for p in PR), 3), flush=True)
    for p in sorted(glob.glob(str(O / "strips.13*.jsonl")), reverse=True):
        b = open(p.replace(".jsonl", ".bin"), "rb"); rows = [json.loads(l) for l in open(p) if l.endswith("\n")]
        for a in range(0, len(rows), 256):
            g = rows[a:a + 256]; fb = []
            for q in g: b.seek(q[4]); fb.append(full(zlib.decompress(b.read(q[5]))))
            n["pictures"] += len(g)
            for i, k, en in PR:
                n["eval"] += len(en) * len(g)
                for x in writes(E, [i], fb, sorted(en), th):
                    if x[5] or x[4] > 64: continue
                    q = g[x[1]]; n["events"] += 1; out.write(json.dumps(dict(pic=q[0], r0=q[1], cam=q[2], P=q[3], no=q[6], foc=q[7], st=k, end=x[2], addr=x[3], len=x[4], w=en[x[2]])) + "\n")
            if time.time() - say > 20: say = time.time(); out.flush(); print(round(say - t0), dict(n), flush=True)
            if time.time() - t0 > secs: print("RESULT", dict(n)); return
    print("RESULT", dict(n))
class Cam:
    """The camera of the walk in the game's own arithmetic, without emulator: goal places on a ring of 8, 30 percent of the way per frame (camera.c), pan distance as in ss_foc.py"""
    def __init__(self, md, base):
        rec = pickle.load(open(O / "camrec.pkl", "rb")); s = {}; f = np.float32
        for cam, r in rec:
            d = 0
            for q, x in r:
                d += {1: -1, 2: 1}.get(cam.get(q, 0), 0) if q > base else 0
                s.setdefault(d % 8, (x["cpos"][0], x["cpos"][2]))
        self.ring, self.y = s, {q: x["P"][1] for q, x in rec[0][1]}; r0 = rec[0][1][0]; self.q0, self.p0, self.pan0, self.P0 = r0[0], r0[1]["p"], r0[1]["pan"], (r0[1]["P"][0], r0[1]["P"][2]); self.T = {}; M = r0[1]["M"]; self.M = M
        for q, x in rec[0][1][1:]:
            v = rec[0][1][q - r0[0] - 1][1]
            for d in range(8):
                gx, gz = s[d]; dx, dy, dz = x["M"][0] - gx, x["M"][1] - v["cpos"][1], x["M"][2] - gz; D = (dx * dx + dy * dy + dz * dz) ** .5; y = md.atan(dz, dx); u = md.sin(0xC00) * D
                self.T[q, d] = u * md.cos(x["f"]) * md.sin(-y) + u * md.sin(x["f"]) * md.cos(-y)
        K, b0 = {}, int(np.frombuffer(f(.3).tobytes(), np.int32)[0])           # the speed itself still creeps towards 0.3 (posHSpeed): one exact value per poll, from the recorded walks
        for i in range(1, len(rec[0][1])):
            for j in range(3, -400, -1):
                k = np.frombuffer(np.int32(b0 + j).tobytes(), np.float32)[0]
                if all(float(f(f(r[i - 1][1]["P"][c]) + f(f(f(r[i][1]["cpos"][c]) - f(r[i - 1][1]["P"][c])) * k))) == r[i][1]["P"][c] for _, r in rec for c in (0, 2)): K[rec[0][1][i][0]] = k; break
        self.K = K; bad = 0
        for cam, r in rec:
            for i in range(5, len(r), 7):
                P, pan, _ = self.at(cam, r[i][0] + 1); bad += tuple(P) != tuple(r[i][1]["P"]) or abs(pan - r[i][1]["pan"]) > .01
        print("camera model: wrong places", bad, "of", sum(len(range(5, len(r), 7)) for _, r in rec), "ring", len(s), flush=True)
    def at(self, cam, r0):
        """camera place frozen by R at poll r0, pan distance, goal place"""
        f = np.float32; x, z = f(self.P0[0]), f(self.P0[1]); pan, d = self.pan0, 0
        for q in range(self.q0 + 1, r0):
            pan += (self.T[q, d % 8] - pan) * .025; c = cam.get(q, 0); d += 1 if c == 2 else -1 if c == 1 else 0; gx, gz = self.ring[d % 8]; k = self.K[q]
            x = f(x + f(f(f(gx) - x) * k)); z = f(z + f(f(f(gz) - z) * k))
        return (float(x), self.y[r0 - 1], float(z)), pan, self.ring[d % 8]
def mutate(rng, cam, r0, base):
    c = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 2, 3))):
        u = rng.random(); ks = sorted(c)
        if u < .5 and ks:
            k = rng.choice(ks); v = c.pop(k); q = max(base + 2, min(r0 - 1, k + rng.choice((-4, -3, -2, -1, 1, 2, 3, 4)))); c[q] = v
        elif u < .85:
            q = rng.randint(base + 2, r0 - 3); h = q + rng.randint(1, 5)
            if q not in c and h not in c and h < r0: v = rng.choice((1, 2)); c[q], c[h] = v, 3 - v
        elif len(ks) > 1:
            i = rng.randrange(len(ks) - 1)
            if c[ks[i]] != c[ks[i + 1]]: c.pop(ks[i]); c.pop(ks[i + 1])
    if rng.random() < .15: r0 = max(base + 12, min(2223, r0 + rng.choice((-1, 1)))); c = {k: v for k, v in c.items() if k < r0}
    return c, r0
def run(secs, seed, th, band):
    import struct, sh_lib as H, ss_foc as FO
    from ss_face import plans, Face
    from sh_render import Quick, f4
    rng, w = random.Random(seed), H.World("none"); F, m = Face(w), w.plain; E = evaluator(); PR, S, X = pairs(E, band, float(os.environ.get("DE_LIM", "1e-4")) if band == "ii8" else 1e-3); BASE = H.BASE
    W = {(k, e): p for _, k, en in PR for e, p in en.items()}; name = {i: k for i, k, _ in PR}
    class Q3(Quick):
        def many(self, xs, a=A, b=B):
            out = []
            for P, foc in xs: self.foc = foc; out += super().many([P], a, b)
            return out
    T = {}; ARR = {}
    def template(no):
        if no in T: return T[no]
        pl = plans()[no]
        while True:
            r0 = rng.randint(BASE + 12, 2223); cam = {k: v for k, v in H.cams(rng, BASE + 2, r0, .85).items() if k < r0}; t = F.make(pl, r0, cam); print("template try", no, r0, cam, len(t), hex(F.last), flush=True)
            if t and w.play(w.tail_state(t[0][1], len(t[0][1]) - 17), t[0][1], cap=1): break
        tail = t[0][1]; tl0 = FO.timeline(w, tail); md = FO.Model(m, tl0); s = FO.timeline(w, tail, r0 + 51)[r0 + 54]; r = Q3(w, tail); base = r.foc; FO.END = 2292
        ref = md.run(s["p"], s["pan"], s["cpos"][0] - s["M"][0], s["cpos"][2] - s["M"][2], None, s["foc"][::2]); w.m.dma_log(False); m.dma_log(False)
        T[no] = (md, base, ref, r); ARR[no] = (C.c_uint32 * 400000)(*([r.stick] * 400000)); return T[no]
    cm = None; now = [None]
    def draw(no, items):
        """items: (cam, r0) -> [(cam, r0, place, focus, strip)]"""
        nonlocal cm
        md, base, ref, r = template(no)
        if not cm: cm = Cam(md, BASE)
        w.m.d.n64_movie(ARR[no], 400000); xs = []
        for cam, r0 in items:
            P, pan, g = cm.at(cam, r0); f = md.run(r0 + 53, pan, g[0] - cm.M[0], g[1] - cm.M[2], None, (cm.M[0], cm.M[2])); xs.append((struct.pack(">3f", *P), (f4(float(base[0]) + f[1] - ref[1]), base[1], f4(float(base[2]) + f[2] - ref[2]))))
        return [(c, r0, *x, s) for (c, r0), x, s in zip(items, xs, r.many(xs))]
    SD = [json.loads(l) for l in open(O / f"seeds.{band}.jsonl") if l.endswith("\n")]
    P = {}
    for s in SD:
        s["cam"] = {int(a): b for a, b in s["cam"].items()}; s["cam"] = {q: v for q, v in s["cam"].items() if q != 2197 and s["cam"].get(q - 1) != v}      # ss_draw3.py did not press at poll 2197 (its own segment border), and a held button is one press
        if any(b not in (1, 2) for b in s["cam"].values()) or (s["st"], s["end"]) not in W or s["len"] < 8: continue
        k = (s["pic"], s["st"], s["end"], s["addr"]); P[k] = dict(s, d=abs(s["addr"] - TG), n=0, best=1 << 30, near=0, gen=0)
    for g in glob.glob(str(O / "pool.*.json")) + glob.glob(str(OD / "pool.*.json")) + glob.glob(str(OD / "dpool.*.json")):
        try: old = json.load(open(g))
        except ValueError: continue
        for s in old:
            s["cam"] = {int(a): b for a, b in s["cam"].items()}
            if (s["st"], s["end"]) in W and not any(s["cam"].get(q - 1) == v for q, v in s["cam"].items()): P[str(s["cam"]), s["st"], s["end"], s["addr"]] = dict(s, n=0, near=0, best=1 << 30)
    P = [p for p in P.values() if "DE_FOCUS" not in os.environ or ((os.environ["DE_FAM"] in ("any", hex(p["end"])) and p.get("D", 999) in (0, 12) and p["d"] <= 0x400) if "DE_FAM" in os.environ else p.get("D", 999) <= 30 and p["d"] <= 0xA0)]; print("seeds", len(P), "pairs", len(W), flush=True); t0, say, n = time.time(), 0, collections.Counter(); sn = 9000 + seed
    out = open(OD / f"live.g{seed}.jsonl", "a"); nf = open(OD / f"near578.{seed}.jsonl", "a"); nseen = set(); binf, idx = open(OD / f"strips.{sn}.bin", "ab"), open(OD / f"strips.{sn}.jsonl", "a"); pos = binf.tell(); seen, hit, known = set(), set(), set(); best = [(1 << 30,)]; vis = collections.Counter(); SHARP = "DE_SHARP" in os.environ
    template(rng.choice(sorted({p["no"] for p in P})))
    found = collections.Counter(); BADEND = {int(x, 16) for x in os.environ.get("SS_SKIP", "").split(",") if x}                      # list ends whose places all stopped the game
    part = [int(x) for x in os.environ.get("SS_PART", "0/1").split("/")]; P = [p for i, p in enumerate(P) if p["end"] not in BADEND and i % part[1] == part[0]]; ne = {p["end"] for p in P} if "DE_FOCUS" in os.environ and os.environ.get("DE_FAM") != "any" else None; PR = [(i, k, {e: q for e, q in en.items() if ne is None or e in ne}) for i, k, en in PR]; PR = [x for x in PR if x[2]]; print("start pool", len(P), "ends", len(ne or ()), "pairs", sum(len(x[2]) for x in PR), flush=True)
    def score(p): return ((1 + p.get("D", 160) / 24) ** -1.5 / (1 + vis[p["end"]] / 300) ** .5 if not SHARP else (1 + max(0, p.get("D", 160) - 12) / 8) ** -2 * 100 / (100 + p["d"])) * (p["w"] ** .5) * (1 + 60 * p["near"] / (p["n"] + 12)) / (1 + min(p["d"], p["best"]) / 0x200) ** .7 / (1 + p["n"] / 80)
    while time.time() - t0 < secs:
        P.sort(key=score, reverse=True); del P[4000:]; p = P[min(len(P) - 1, int(rng.expovariate(1 / (40 if SHARP else 10))))]; vis[p["end"]] += 16
        try:
            q = {}
            for _ in range(320):
                c = mutate(rng, p["cam"], p["r0"], BASE)
                for _ in range(rng.choice((0, 0, 1, 2)) if "DE_FAM" in os.environ else 0): c = mutate(rng, *c, BASE)
                if any(c[0].get(q0 - 1) == v for q0, v in c[0].items()): continue                    # the same button in two polls in a row is ONE press for the game
                k = (p["no"], c[1], tuple(sorted(c[0].items())))
                if k in seen or not cm and 0: continue
                if cm:
                    a, b = cm.at(p["cam"], p["r0"])[0], cm.at(*c)[0]; dd = math.dist(a, b)
                    if dd > (70 if "DE_FAM" not in os.environ else rng.choice((70, 150, 300))): continue
                q[k] = c
                if len(q) >= 96: break
            if not q: p["n"] += 40; n["empty"] += 1; continue
            seen |= set(q); D = draw(p["no"], list(q.values()))
        except Exception as x:
            if sum(n.values()) < 3: import traceback; traceback.print_exc(file=sys.stdout); sys.stdout.flush()
            n[str(x)[:40]] += 1; p["n"] += 40; continue
        fb = [full(x[4]) for x in D]; n["pictures"] += len(D); p["n"] += len(D)
        for i, k, en in PR:
            ev = dewrites(E, [i], fb, sorted(en), th); n["eval"] += len(fb) * len(en)
            for x in ev:
                if x[5] or x[4] > 64: continue
                DK, TT = dark(x); c, r0, Pb, foc, strip = D[x[1]]; d = abs(x[3] - TT); n["dark"] += DK < 13; n["dark < 0x400"] += DK < 13 and d < 0x400; best[0] = min(best[0], (d // 8 + DK, hex(d), DK, hex(x[2]))); n["events"] += 1; n["< 0x400"] += d < 0x400; n["< 0x80"] += d < 0x80
                if k == p["st"] and x[2] == p["end"]: 
                    if d < 0x3000 and x[3] not in p.setdefault("set", {p["addr"]}): p["set"].add(x[3]); p["near"] += 1; p["best"] = min(p["best"], d)
                if d < (0x4000 if "DE_FOCUS" not in os.environ else 0x200) and ("DE_FOCUS" not in os.environ or DK < 60 and ("DE_FAM" not in os.environ or DK in (0, 12))) and (k, x[2], x[3], DK // 8) not in known and x[2] not in BADEND: known.add((k, x[2], x[3], DK // 8)); P.append(dict(D=DK, cam=c, r0=r0, no=p["no"], st=k, end=x[2], addr=x[3], len=x[4], w=en[x[2]], d=d, n=0, best=1 << 30, near=0, gen=p["gen"] + 1, pic=""))
                if x[3] <= 0x32D58C < x[3] + x[4]: n["over the byte"] += 1
                if x[3] in (0x32D570, 0x32D578) and x[4] == 32 and (x[1], hash(strip)) not in hit:
                    hs, _ = SS.cells(E, [j for j, _, _ in PR], [fb[x[1]]], sorted(X), th); hit.add((x[1], hash(strip)))
                    for (h2, h6) in {(h[2], h[6]) for h in hs}:
                        h = next(h for h in hs if (h[2], h[6]) == (h2, h6)); z = SS.verdict(h)
                        if h6 not in (0x32D570, 0x32D578): continue
                        r = h[10:26]; key = (h2, h6, tuple(r)); mute = not r[3] >> 24 and not r[5] >> 24 and r[7] >> 24 and h[7] == 32 and not h[8]; n["at the address"] += 1
                        if key not in nseen: nseen.add(key); nf.write(json.dumps(dict(end=hex(h2), a=hex(h6), raw=z["raw"], mute=bool(mute), st=[name[g[0]] for g in hs if (g[2], g[6]) == (h2, h6)][:6])) + "\n"); nf.flush(); n["different data"] += 1; n["audio byte 0"] += not r[3] >> 24; n["reset 0"] += not r[5] >> 24
                        if not mute: continue
                        reset = 0; st = [name[g[0]] for g in hs if (g[2], g[6]) == (h2, h6)]; n["PLACE" if not reset else "reset byte"] += 1
                        zz = zlib.compress(strip[:640 * 42], 1); pic = H.pic(fb[x[1]]); idx.write(json.dumps([pic, r0, {str(a): b for a, b in c.items()}, Pb.hex(), pos, len(zz), p["no"], [float(v) for v in foc]]) + "\n"); binf.write(zz); idx.flush(); binf.flush()
                        z.update(band=band, pic=pic, r0=r0, cam={str(a): b for a, b in c.items()}, P=Pb.hex(), tpl=p["no"], file=f"strips.{sn}.jsonl", off=pos, len=len(zz), states=len(st), of=len(PR), good=not reset, pend=X.get(h2, 0), pstate=sum(S[s] for s in st), stl=st, gen=p["gen"] + 1); pos += len(zz)
                        out.write(json.dumps(z) + "\n"); out.flush()
                        found[h2] += not reset
                        if not reset: print("PLACE", band, pic, z["end"], z["write"], "dbg", z["dbg"], f"{len(st)}/{len(PR)}", "P(end) %.4f P(state) %.3f" % (z["pend"], z["pstate"]), "gen", p["gen"] + 1, flush=True)
        if time.time() - say > 45: say = time.time(); json.dump([{a: b for a, b in q.items() if a != "set"} for q in P[:1500]], open(OD / f"dpool.{seed}.json", "w")); print(round(say - t0), dict(n), "best", best[0], "pool", len(P), "top", [(hex(q["d"]), q["gen"], q["n"], q["near"], "%.4f" % q["w"], q.get("D"), hex(q["end"])) for q in P[:4]], flush=True)
    print("RESULT", dict(n))
if __name__ == "__main__":
    faulthandler.dump_traceback_later(900)
    if sys.argv[1] == "seeds": seeds(float(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else: run(float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
