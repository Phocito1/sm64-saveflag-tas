"""S-12: rf_steer.py for many cameras of one group (rf_equiv.py): argument 3 = root pictures; every deterministic case (camera, R poll, speed decays) is played once over all processes. Step 3: steer a picture in one setting (default ii8). SEARCH ONLY (states, L2; no RAM write).
    RF_HEAD=2.6 python scripts/rf_steer.py <seconds> <seed> <pictures, comma separated, or @file> [setting ii8] [kind filter]
Movement (stick aiming) comes from a recompiler console behind the old head; the tail is then played behind the new head in the wanted setting. Variant = camera of a stored play with this picture + another movement plan of the
same kind + other speed decays. Late C-down patterns are walked as a tree of states. A sound whose (list end, RSP state) hits by the offline model is played with real pictures. -> runs/rf/hits.<seed>.jsonl, runs/rf/joint/<head>.<setting>.<kind>.<seed>.jsonl"""
import collections, glob, json, os, random, sys, time, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import rf_lib as F
from rf_lib import L, D, n64, CD, CL, CR, CU, R
from fast_plans import first
secs, seed, pics = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
setting = sys.argv[4] if len(sys.argv) > 4 else "ii8"
pics = [l.strip() for l in open(pics[1:]) if l.strip()] if pics[0] == "@" else pics.split(",")
t0, rng, n, E = time.time(), random.Random(seed), collections.Counter(), L.Eval()
E.ev.add(*L.P_first())
(D / "joint").mkdir(exist_ok=True); (D / "jstates").mkdir(exist_ok=True)


class Mover(L.World):
    """fast_lib.World with one plain recompiler console from its own copy of the library"""
    def __init__(self):
        d = n64.N64.__init__.__defaults__
        n64.DLL = n64.ROOT / "external/ac/plain_rr.dll"
        self.g = L.Gen()
        self.plain, self.m, self.n = self.g.t.m, None, 0


def famof(q):
    return "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))


SRC, FB = collections.defaultdict(list), {}
for g in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    for l in open(g):
        if l[9:17] in pics and l.endswith("\n"):
            q = json.loads(l)
            SRC[q["pic"]].append(q)
            if q["pic"] not in FB:
                with open(g.replace(".jsonl", ".bin"), "rb") as b:
                    b.seek(q["off"]); FB[q["pic"]] = zlib.decompress(b.read(q["len"]))
more = set()
for g in glob.glob(str(D / "cams.*.jsonl")):                     # cameras found near the pictures (rf_cams.py)
    for l in open(g):
        if l.endswith("\n") and (l[9:17] in pics or f'"root": "{pics[0]}"' in l):
            q = json.loads(l); SRC[q["pic"]].append(q); more.add(q["pic"])
            if q["pic"] not in FB: FB[q["pic"]] = zlib.decompress(bytes.fromhex(q["fb"]))
roots = list(pics)
pics = sorted(set(p for p in pics if SRC[p]) | more)
fams = {p: SRC[p][0]["fam"] for p in pics}
PLANS = collections.defaultdict(list)
for p in glob.glob("runs/fast/plans.*.jsonl"):
    for l in open(p):
        for q in json.loads(l)["plans"]:
            k = famof(q)
            if k in fams.values(): PLANS[k].append(q)
print("pictures", {p: (fams[p], len(SRC[p]), len(PLANS[fams[p]])) for p in pics}, flush=True)
mv = Mover()
w = F.World(setting)
print("ready", round(time.time() - t0), flush=True)
ENDS = [list(range(0x1D1C00, 0x1D2400, 8)), list(range(0x1D4F00, 0x1D5900, 8))]
SEEN, ends, sts = {}, collections.Counter(), collections.Counter()
log = open(D / f"hits.{seed}.jsonl", "a")
want, good = collections.Counter(), collections.Counter()


def look(i, k, pic, buf):
    if (k, pic) not in SEEN:
        f = D / "jstates" / f"{k}.z"
        if not f.exists():
            f.write_bytes(E.dump(i))
        SEEN[k, pic] = {}
        for h in L.cells(E, [i], [FB[pic]], ENDS[buf], 2):
            fl, s = h[7], L.stars(h[5:])[1]
            SEEN[k, pic][h[2]] = (f"{fl:08x}", s, F.fast(fl, s))
    return SEEN[k, pic]


ONLY = [[int(x) for x in p.split(",")] for p in os.environ.get("RF_PATS", "").split(";") if p]
HOW = collections.Counter()
DONE, dpos, cpos, told, YIELD = set(), {}, {}, [0], collections.defaultdict(lambda: [0, 0.0])
EV = {}


def sync():
    """cases that any process has played, new cameras"""
    told[0] = time.time()
    for g in glob.glob(str(D / f"cases.{F.HTAG}.{setting}.*.jsonl")):
        with open(g, "rb") as h:
            h.seek(dpos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                dpos[g] = dpos.get(g, 0) + len(l); j = json.loads(l); DONE.add(j["case"]); y = YIELD[j["cam"]]; y[0] += 1; y[1] += j["near"]
    for g in glob.glob(str(D / "cams.*.jsonl")):
        with open(g, "rb") as h:
            h.seek(cpos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                cpos[g] = cpos.get(g, 0) + len(l)
                if b'"root": "' + roots[0].encode() in l:
                    q = json.loads(l)
                    if (q["r0"], str(q["cam"])) in CK: continue
                    CK.add((q["r0"], str(q["cam"]))); SRC[q["pic"]].append(q); fams[q["pic"]] = q["fam"]
                    if q["pic"] not in FB: FB[q["pic"]] = zlib.decompress(bytes.fromhex(q["fb"]))
    pics[:] = [p for p in SRC if SRC[p]]


CK = {(q["r0"], str(q["cam"])) for p in pics for q in SRC[p]}
cases = open(D / f"cases.{F.HTAG}.{setting}.{seed}.jsonl", "a")


def variant():
    if time.time() - told[0] > 30: sync()
    for _ in range(400):
        pic = rng.choice(pics); j, fam = rng.choice(SRC[pic]), fams[pic]
        pl = dict(rng.choice(PLANS[fam])); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
        total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
        free = [x + 1 for x in js[:-1] if x + 1 != 2222]
        k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
        ck = f"{j['r0']} {j['cam']}"; case = f"{ck} {pl['early']} {pl['late']}" + (f" {ONLY}" if ONLY else "")
        pl["cu"] = rng.randint(j["r0"] - 2190 + 2, 51) if os.environ.get("RF_CU") else 0     # C-up while R holds the camera: takes the zoom of an earlier C-down back, so the late C-down sounds are those of an unzoomed camera
        if pl["cu"]: ck += " cu"; case = case.replace(ck[:-3], ck, 1) + f" cu{pl['cu']}"
        y = YIELD[ck]
        if case not in DONE and (y[0] < (8 if ONLY else 3) or rng.random() < .1 + 6 * y[1] / y[0]): break
    else:
        n["nothing new"] += 1; time.sleep(5); told[0] = 0; return
    DONE.add(case); n["variants"] += 1
    near0 = sum(v for q, v in want.items() if q <= 32)
    try: play_case(pic, j, fam, pl)
    finally:
        cases.write(json.dumps(dict(case=case, cam=ck, near=sum(v for q, v in want.items() if q <= 32) - near0)) + "\n"); cases.flush()


def play_case(pic, j, fam, pl):
    x = mv.make(pl, j["r0"], j["kick"] if "kick" in j else (0 if pl["xs"][1] <= -79900 else 1), {int(k): v for k, v in j["cam"].items()})
    if not x:
        n["missed"] += 1
        return
    t = list(x[0])
    if pl["cu"]: t[pl["cu"]] = f"{int(t[pl['cu']], 16) | CU << 16:08x}"
    ln, c, S = len(t), collections.Counter(), []

    def leaf(pat, u, a):
        n["sounds"] += 1; c["n"] += 1
        if not a or not a[0]:
            n["no derail"] += 1
        else:
            i, k = E.add(a[1])
            if i >= 0:
                can = look(i, k, pic, int(a[0] > 0x1D4000))
                E.d.fe_drop(i)
                ends[a[0]] += 1; sts[k] += 1
                S.append([a[0], k, pat])
                if can:
                    c["can"] += 1; n["state can hit"] += 1
                    want[min(abs(a[0] - e) for e in can)] += 1
                if a[0] in can:
                    n["PREDICTED"] += 1
                    b = w.play([f"{v:08x}" for v in u], long=40)
                    r = dict(want=pic, pic=b and b["pic"], end=b and hex(b["end"]), st=k, pred=can[a[0]])
                    if b:
                        r.update(changed=b["changed"], flags=b["flags"], stars=b["stars"], alive=b["alive"], odd=b["odd"], vi=b["vi"], wr=b["wr"][:4])
                        n["HIT"] += b["changed"]; n["HIT alive"] += b["changed"] and b["alive"]
                    log.write(json.dumps(dict(**r, head=F.HTAG, set=setting, late=pat, plan=dict(plan=pl, r0=j["r0"], cam=j["cam"]), tail=[f"{v:08x}" for v in u])) + "\n"); log.flush()
                    print("PLAY", r, pat, flush=True)
        return c["n"] >= 9 and not c["can"]

    if ONLY:                                                 # RF_PATS="55,58;55,58,60": these late patterns only
        for pat in ONLY:
            u = [int(v, 16) for v in t]
            for q in pat: u[q] |= CD << 16
            if not w.to(w.p, w.base, F.H0 + u, ln - 13): n["stopped"] += 1; break
            a = w.end(ln, 40); HOW[hex(a[0])[-4:] if a and 0 < a[0] < 0x1D1D00 else "other"] += 1
            leaf(pat, u, a)
    elif walk(t, ln - 13, ln - 8, leaf) is None:
        n["stopped"] += 1
    if S:
        open(D / "joint" / f"{F.HTAG}.{setting}.{fam}.{seed}.jsonl", "a").write(json.dumps(dict(pic=pic, r0=j["r0"], cam=j["cam"], cu=pl["cu"], early=pl["early"], late=pl["late"], s=S)) + "\n")


def walk(t, lo, hi, leaf, most=160, gap=2):
    """ac_lib.tree, with the leaf count limited"""
    p, cnt = w.p, [0]
    ln, base = len(t), [int(v, 16) for v in t]
    if not w.to(p, w.base, w.inputs(t), lo):
        return None

    def go(st, k, u, pat, here):
        if cnt[0] >= most or time.time() - t0 > secs:
            return True
        for press in ((0, 1) if rng.random() < .5 else (1, 0)):
            if press and pat and pat[-1] > k - gap:
                continue
            u2 = list(u)
            if press:
                u2[k] |= CD << 16
            if not here:
                w.load(p, st)
            here = False
            p.movie(F.H0 + u2 + [R] * 400)
            if k == hi:
                cnt[0] += 1
                if leaf(pat + [k] * press, u2, w.end(ln)):
                    return True
                continue
            v = p.vi
            p.dma_log(True)
            while p.polls < F.HEAD + k + 1 and p.vi < v + 12:
                p.frame()
            if p.polls < F.HEAD + k + 1 or any(x[4] for x in p.dma_log(True)):
                n["early or stopped"] += 1
                continue
            if go(p.save(), k + 1, u2, pat + [k] * press, True):
                return True
        return False
    return go(p.save(), lo, base, [], True), cnt[0]


say = 0
while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), "distance", sorted(want.items())[:5], dict(HOW), "ends", len(ends), "states", len(sts), [(k[:4], v) for k, v in sts.most_common(5)], flush=True)
    variant()
print("RESULT", seed, dict(n), sorted(want.items())[:12], flush=True)

