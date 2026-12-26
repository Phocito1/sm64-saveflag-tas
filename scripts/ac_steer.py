"""S-09 step 2: steer one stored picture in the INTERPRETER build. SEARCH ONLY (states, L2; no RAM write).
    python scripts/ac_steer.py <seconds> <seed> <picture> [kind filter]
Movement (stick aiming) is made in the recompiler build, which moves Mario identically and is faster; every sound is then played in the interpreter build. Variant = camera of a stored play with this picture
+ another movement plan and other speed decays. Late C-down patterns as a tree (ac_lib.tree). -> runs/ac/hits.<seed>.jsonl, runs/ac/steer.<seed>.jsonl"""
import collections, glob, json, os, random, sys, time, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import ac_lib as A
from ac_lib import L, D, n64
from fast_plans import first
secs, seed, pic = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
t0, rng, n, E = time.time(), random.Random(seed), collections.Counter(), L.Eval()
E.ev.add(*L.P_first())


class Mover(L.World):
    """fast_lib.World with one plain console in our recompiler setting, from its own copy of the library"""
    def __init__(self):
        d = n64.N64.__init__.__defaults__
        n64.N64.__init__.__defaults__ = d[:-1] + (True,)
        n64.DLL = n64.ROOT / "external/ac/plain_rr.dll"
        self.g = L.Gen()
        self.plain, self.m, self.n = self.g.t.m, None, 0
        n64.N64.__init__.__defaults__ = d


SRC = []
for g in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    for l in open(g):
        if l.startswith('{"pic": "' + pic) and l.endswith("\n"):
            SRC.append((g, json.loads(l)))
fam = sys.argv[4] if len(sys.argv) > 4 else SRC[0][1]["fam"]
SRC = [x for x in SRC if x[1]["fam"] == fam]
g, j = SRC[0]
with open(g.replace(".jsonl", ".bin"), "rb") as b:
    b.seek(j["off"])
    fb = zlib.decompress(b.read(j["len"]))
PLANS = [q for p in glob.glob("runs/fast/plans.*.jsonl") for l in open(p) for q in json.loads(l)["plans"] if "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)))) == fam]
print("picture", pic, "kind", fam, "stored plays", len(SRC), "plans", len(PLANS), flush=True)
mv = Mover()
print("mover ready", round(time.time() - t0), flush=True)
w = A.IW()
print("ready", round(time.time() - t0), flush=True)
ENDS = [list(range(0x1D1C00, 0x1D2400, 8)), list(range(0x1D4F00, 0x1D5900, 8))]
WIDE = [int(x) for x in os.environ.get('WIDE', '').split(',') if x]
SEEN, ends, log, rec = {}, collections.Counter(), open(D / f"hits.{seed}.jsonl", "a"), open(D / f"steer.{seed}.jsonl", "a")
want = collections.Counter()


def variant():
    j = rng.choice(SRC)[1]
    pl = dict(rng.choice(PLANS))
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    if rng.random() < .8:
        k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
    n["variants"] += 1
    x = mv.make(pl, j["r0"], j["kick"], {int(k): v for k, v in j["cam"].items()})
    if not x:
        n["missed"] += 1
        return
    tail, info = x[0], dict(plan=pl, r0=j["r0"], kick=j["kick"], cam=j["cam"])
    ln, c, S = len(tail), collections.Counter(), []

    def leaf(pat, t, a):
        n["sounds"] += 1
        c["n"] += 1
        if not a or not a[0]:
            n["no derail"] += 1
        else:
            i, k = E.add(a[1])
            if i >= 0:
                if k not in SEEN:
                    f = D / "jstates" / f"{k}.z"
                    if not f.exists():
                        f.write_bytes(E.dump(i))
                    SEEN[k] = {h[2]: h[7] for h in L.cells(E, [i], [fb], ENDS[a[0] > 0x1D4000], 2)}
                E.d.fe_drop(i)
                ends[a[0]] += 1
                S.append([a[0], k, pat])
                if SEEN[k]:
                    c["can"] += 1
                    n["state can hit"] += 1
                    d = min(abs(a[0] - e) for e in SEEN[k])
                    want[d] += 1
                    c["near"] += d <= 0x40
                if a[0] in SEEN[k]:
                    n["PREDICTED"] += 1
                    b = w.play([f"{v:08x}" for v in t], cap=60, long=40)
                    r = dict(pic=b and b["pic"], end=b and hex(b["end"]), st=k, pred=f"{SEEN[k][a[0]]:08x}")
                    if b and b["changed"]:
                        fl, s = L.stars(bytes.fromhex(b["save"]))
                        n["HIT"] += 1
                        n["alive"] += b["alive"]
                        r.update(HIT=b["wr"], flags=f"{fl:08x}", stars=s, key=bool(fl & 0xA0), alive=b["alive"], odd=b["odd"], vi=b["vi"], save=b["save"])
                        log.write(json.dumps(dict(**r, late=pat, plan=info, tail=[f"{v:08x}" for v in t])) + "\n")
                        log.flush()
                    else: open(D / "notreal.jsonl", "a").write(json.dumps(dict(**r, late=pat, sound_end=a[0], tail=[f"{v:08x}" for v in t])) + "\n")
                    print("PLAY", {k: v for k, v in r.items() if k != "save"}, pat, flush=True)
        if not WIDE and c["n"] >= 10 and not c["near"] or not WIDE and c["n"] >= 40 and c["near"] * 12 < c["n"]:
            return True

    if not WIDE:
        if A.tree(w, tail, ln - 17, ln - 8, leaf, rng=rng) is None:
            n["stopped"] += 1
    elif not w.to(w.p, w.base, w.inputs(tail), ln - 18):
        n["stopped"] += 1
    else:                                                  # many variants, few patterns: early presses change the list end only a little
        st, base = w.p.save(), [int(v, 16) for v in tail]
        for i in range(14):
            q = [] if not i else [d for d in WIDE if rng.random() < .35]
            t = list(base)
            for d in q:
                t[ln - d] |= (rng.choice((A.CD, A.CD, A.CL, A.CR)) if rng.random() < .3 else A.CD) << 16
            w.load(w.p, st)
            w.p.movie(w.inputs(t) + [A.R] * 400)
            c["near"] = 1
            leaf(q, t, w.end(ln, 40))
    if S:
        open(D / "joint" / f"{fam}.{seed}.jsonl", "a").write(json.dumps(dict(pic=pic, early=pl["early"], late=pl["late"], s=S)) + "\n")
    rec.write(json.dumps(dict(pic=pic, early=pl["early"], late=pl["late"], v=pl["v"], sounds=c["n"], can=c["can"], near=c["near"])) + "\n")
    rec.flush()


say = 0
while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), "distance to the wanted end", sorted(want.items())[:6], "ends", [(hex(e), v) for e, v in ends.most_common(6)], flush=True)
    variant()
print("RESULT", seed, dict(n), sorted(want.items())[:12], flush=True)


