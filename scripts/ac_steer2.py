"""S-09: copy of ac_steer.py for the many cameras of ac_cams.py: find inputs whose list end fits the picture in the INTERPRETER build. No play after the hit; ac_dual.py then plays the inputs from power-on in both settings.
    python scripts/ac_steer2.py <seconds> <seed>
Original text: steer one stored picture in the INTERPRETER build. SEARCH ONLY (states, L2; no RAM write).
    python scripts/ac_steer.py <seconds> <seed> <picture> [kind filter]
Movement (stick aiming) is made in the recompiler build, which moves Mario identically and is faster; every sound is then played in the interpreter build. Variant = camera of a stored play with this picture
+ another movement plan and other speed decays. Late C-down patterns as a tree (ac_lib.tree). -> runs/ac/hits.<seed>.jsonl, runs/ac/steer.<seed>.jsonl"""
import collections, glob, json, os, random, sys, time, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import ac_lib as A
from ac_lib import L, D, n64
from fast_plans import first
secs, seed = float(sys.argv[1]), int(sys.argv[2])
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


FAMK = "-4_2236_8_5960_-3410000.0"
fam = FAMK
SRC, seenl = [], set()


def refresh():
    for g in glob.glob(str(D / "cams.*.jsonl")):
        for l in open(g):
            if l.endswith("\n") and l not in seenl:
                seenl.add(l)
                q = json.loads(l)
                SRC.append(dict(pic=q["pic"], r0=q["r0"], cam=q["cam"], kick=q["kick"], ends={int(e, 16) for e in q["ends"]}))


refresh()
PLANS = [q for p in glob.glob("runs/fast/plans.*.jsonl") for l in open(p) for q in json.loads(l)["plans"] if "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)))) == fam]
print("cameras", len(SRC), "plans", len(PLANS), flush=True)
mv = Mover()
print("mover ready", round(time.time() - t0), flush=True)
w = A.IW()
print("ready", round(time.time() - t0), flush=True)
ENDS = [list(range(0x1D1C00, 0x1D2400, 8)), list(range(0x1D4F00, 0x1D5900, 8))]
WIDE = [int(x) for x in os.environ.get('WIDE', '17,16,15,14,13,12,8').split(',') if x]
SEEN, ends, log, rec = {}, collections.Counter(), open(D / f"dhits.{seed}.jsonl", "a"), open(D / f"dsteer.{seed}.jsonl", "a")
want = collections.Counter()


def variant():
    j = rng.choice([c for c in SRC if max(c["ends"]) == rng.choice(sorted({max(c["ends"]) for c in SRC}))] or SRC)
    pl = dict(rng.choice(PLANS))
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
    pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
    n["variants"] += 1
    x = mv.make(pl, j["r0"], 0 if pl["xs"][1] <= -79900 else 1, {int(k): v for k, v in j["cam"].items()})
    if not x:
        n["missed"] += 1
        return
    tail, info = x[0], dict(plan=pl, r0=j["r0"], cam=j["cam"])
    ln, base = len(tail), [int(v, 16) for v in tail]
    if not w.to(w.p, w.base, w.inputs(tail), ln - 18):
        n["stopped"] += 1
        return
    st, S = w.p.save(), []
    for q in [[]] + [[8]] + [[d for d in WIDE if rng.random() < .35] for _ in range(6)]:
        if S and S[0][0] == 0:
            break
        t = list(base)
        for d in q:
            t[ln - d] |= A.CD << 16
        w.load(w.p, st)
        w.p.movie(w.inputs(t) + [A.R] * 400)
        a = w.end(ln, 40)
        n["sounds"] += 1
        S.append([a[0] if a else 0, None, q])
        if not a or not a[0]:
            n["no derail"] += 1
            continue
        ends[a[0]] += 1
        d = min(abs(a[0] - e) for e in j["ends"])
        want[d] += 1
        if d == 0:
            i, k = E.add(a[1])
            E.d.fe_drop(i)
            n["HIT"] += 1
            log.write(json.dumps(dict(pic=j["pic"], end=hex(a[0]), st=k, late=q, plan=info, tail=[f"{v:08x}" for v in t])) + "\n")
            log.flush()
            print("HIT", j["pic"], hex(a[0]), k, "early", pl["early"], pl["late"], "late", q, "cam", j["cam"], flush=True)
    rec.write(json.dumps(dict(pic=j["pic"], early=pl["early"], late=pl["late"], cam=j["cam"], v=pl["v"], signs=pl["signs"], s=S)) + "\n")
    rec.flush()


say = 0
while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), "distance to the wanted end", sorted(want.items())[:6], "ends", [(hex(e), v) for e, v in ends.most_common(6)], flush=True)
        refresh()
    variant()
print("RESULT", seed, dict(n), sorted(want.items())[:12], flush=True)


