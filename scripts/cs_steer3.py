"""S-17 step 5: cs_steer2.py, but the picture of every case is drawn for real first (a delay changes the picture a little: ef9bb79a at delay 13 became 264cb782 and missed). CS_ANY=1 also takes slow flags. S-17 step 4: cs_steer.py with idle polls while Mario stands at the elevator (poll 2188; same movement and camera afterwards, runs/cs/wait_2188.log): CS_DS=list of delays; yield is counted per delay. S-17 step 3: steer known key pictures in the corrected sound model. SEARCH ONLY (states, L2; no RAM write). From rf_steer3.py (S-12).
    python scripts/cs_steer3.py <seconds> <seed> <root pictures, comma separated, or 64 or fast> [first setting cm0] [others cm733,cm366,cm1099]
Movement (stick aiming) comes from a recompiler console behind the old head; the tail is then played behind head 2.6. Late C-down patterns are walked as a tree of states in the first setting.
A sound whose (list end, RSP state) hits by the offline model is looked up in the other settings (plain core), then played with real pictures in those where it should hit. -> runs/cs/hits.<seed>.jsonl, runs/cs/joint/<set>.<seed>.jsonl"""
import collections, glob, hashlib, json, os, random, sys, time, zlib
import cs_lib as S
from cs_lib import F, L, D, R, n64
from n64 import CD, CU
from fast_plans import first
secs, seed, roots = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
s1, OTH = (sys.argv[4] if len(sys.argv) > 4 else "cm0"), (sys.argv[5] if len(sys.argv) > 5 else "cm733,cm366,cm1099").split(",")
roots = {"64": "a702f24a,ee119773,6859f5c9", "fast": "ef9bb79a", "2008": "27757a03,e002eb38"}.get(roots, roots).split(",")
MIX = os.environ.get("CS_CU", "0.3")                                 # share of cases with a C-up while R holds the camera
t0, rng, n, E = time.time(), random.Random(seed), collections.Counter(), L.Eval()
E.ev.add(*L.P_first()); (D / "joint").mkdir(exist_ok=True)
HEAD0, HH = F.HEAD, F.H0; HEAD, H0 = HEAD0, HH; DS = [int(v) for v in os.environ["CS_DS"].split(",")] if "CS_DS" in os.environ else list(range(61)); STAND = 2188


class Mover(L.World):
    def __init__(self):
        n64.DLL = n64.ROOT / "external/ac/plain_rr.dll"
        self.g = L.Gen(); self.plain, self.m, self.n = self.g.t.m, None, 0


def famof(q): return "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))


SRC, FB, CK, pos = [], {}, set(), {}
FILES = ["runs/rf/cams.*.jsonl", "runs/rf/multi.*.jsonl", str(D / "cams.*.jsonl")]


def cams():
    for g in [x for p in FILES for x in glob.glob(p)]:
        with open(g, "rb") as h:
            h.seek(pos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                pos[g] = pos.get(g, 0) + len(l); q = json.loads(l)
                if q["pic"] not in roots and q.get("root") not in roots: continue
                k = (q["r0"], str(sorted(q["cam"].items())))
                if k in CK: continue
                CK.add(k); SRC.append(dict(pic=q["pic"], r0=q["r0"], cam=q["cam"], kick=q.get("kick"), fam=q["fam"]))
                if q["pic"] not in FB: FB[q["pic"]] = zlib.decompress(bytes.fromhex(q["fb"]))


cams()
fams = {q["fam"] for q in SRC}; PLANS = collections.defaultdict(list)
for p in glob.glob("runs/fast/plans.*.jsonl"):
    for l in open(p):
        for q in json.loads(l)["plans"]:
            if famof(q) in fams: PLANS[famof(q)].append(q)
print("cameras", len(SRC), "pictures", len(FB), "plans", {k: len(v) for k, v in PLANS.items()}, flush=True)
mv = Mover(); w = S.Con(s1); dr = None; ALL = [s1] + OTH; BS, B1, BD = {}, None, collections.OrderedDict(); B0 = {s1: w.base(HH, STAND + 1, s1)}
print("ready", round(time.time() - t0), flush=True)
ENDS = [list(range(0x1D1C00, 0x1D2400, 8)), list(range(0x1D4F00, 0x1D5900, 8))]
ANY = "CS_ANY" in os.environ; SEEN, ends, sts, want, DONE, dpos, told, YIELD = {}, collections.Counter(), collections.Counter(), collections.Counter(), set(), {}, 0, collections.defaultdict(lambda: [0, 0.0])
log, cases = open(D / f"hits.{seed}.jsonl", "a"), open(D / f"cases.{s1}.{seed}.jsonl", "a")


def base_d(s, d):
    """State before the glitch input behind the head with d idle polls, in setting s"""
    if (s, d) not in BD:
        f = D / "base" / f"d_{F.HTAG}_{s}_{d}.z"
        if not f.exists():
            if s not in B0: B0[s] = w.base(HH, STAND + 1, s)
            e = HH[:STAND] + [0] * d + HH[STAND:]; w.set(s); w.load(B0[s]); w.m.movie(e + [R] * 400)
            while w.m.polls < HEAD0 + d - 1: w.m.frame()
            q = w.save(); w.set(s1); g = f.with_suffix(f".{os.getpid()}"); g.write_bytes(zlib.compress(S.pickle.dumps(q), 1)); os.replace(g, f)
        BD[s, d] = S.pickle.loads(zlib.decompress(f.read_bytes()))
        while len(BD) > 24: BD.popitem(last=False)
    return BD[s, d]


def delay(d):
    """from now on the head has d idle polls"""
    global HEAD, H0, B1
    HEAD, H0 = HEAD0 + d, HH[:STAND] + [0] * d + HH[STAND:]; B1 = base_d(s1, d); BS.clear()


def look(i, k, pic, buf):
    if (k, pic, buf) not in SEEN:
        f = D / "jstates" / f"{k}.z"
        if not f.exists(): f.write_bytes(E.dump(i))
        SEEN[k, pic, buf] = {h[2]: (f"{h[7]:08x}", L.stars(h[5:])[1]) for h in L.cells(E, [i], [FB[pic]], ENDS[buf], 1) if ANY or h[7] & 0xA0 and h[7] & 0x200 and L.stars(h[5:])[1] < 50}
    return SEEN[k, pic, buf]


def sync():
    global told
    told = time.time(); cams()
    for g in glob.glob(str(D / f"cases.{s1}.*.jsonl")):
        with open(g, "rb") as h:
            h.seek(dpos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                dpos[g] = dpos.get(g, 0) + len(l); j = json.loads(l); DONE.add(j["case"]); y = YIELD[j["cam"]]; y[0] += 1; y[1] += j["near"]


def end(ln, frames):
    """On to the first long DMA -> (list end, snapshot of the frame start) or None"""
    p = w.m; p.dma_log(True)
    for _ in range(frames):
        pre = (p.rdram(), p.rsp_mem(), p.read(p.u32(S.sym("gAudioTask")), 0x50)); p.frame()
        for x in p.dma_log(True):
            if x[4] == 255: return (x[1] if x[2] == 0x380 and not x[0] else 0), pre
        if p.polls > HEAD + ln + 3: break


def sound(setting, st, u, ln):
    """(end, state key, id) of tail u in a setting"""
    w.set(setting); w.load(st); p = w.m; p.movie(H0 + u + [R] * 400)
    while p.polls < HEAD + ln - 12: p.frame()
    a = end(ln, 60); w.set(s1)
    return a


def variant():
    if time.time() - told > 30: sync()
    for _ in range(400):
        j = rng.choice(SRC); fam = j["fam"]
        pl = dict(rng.choice(PLANS[fam])); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
        total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"]); free = [x + 1 for x in js[:-1] if x + 1 != 2222]
        k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
        pl["cu"] = rng.randint(j["r0"] - 2190 + 2, 51) if rng.random() < float(MIX) else 0
        pl["d"] = rng.choice(DS); ck = f"d{pl['d']}"; case = f"{pl['d']} {j['r0']} {j['cam']} {bool(pl['cu'])} {pl['cu']} {pl['early']} {pl['late']}"; y = YIELD[ck]
        if case not in DONE and (y[0] < 2 or rng.random() < .1 + 6 * y[1] / y[0]): break
    else: n["nothing new"] += 1; time.sleep(5); return
    DONE.add(case); n["variants"] += 1; near0 = sum(v for q, v in want.items() if q <= 32)
    try: play_case(j, pl)
    finally: cases.write(json.dumps(dict(case=case, cam=ck, near=sum(v for q, v in want.items() if q <= 32) - near0)) + "\n"); cases.flush()


def play_case(j, pl):
    global dr
    pic = j["pic"]; kick = j["kick"] if j["kick"] is not None else 0 if pl["xs"][1] <= -79900 else 1
    x = mv.make(pl, j["r0"], kick, {int(k): v for k, v in j["cam"].items()})
    if not x: n["missed"] += 1; return
    t = [int(v, 16) for v in x[0]]
    if pl["cu"]: t[pl["cu"]] |= CU << 16
    delay(pl["d"]); ln, c, J = len(t), collections.Counter(), []
    if dr is None: dr = S.Con(s1, True)
    dr.set(s1)
    if not dr.play(B1, H0 + t, HEAD + ln - 2, cap=1): n["no picture"] += 1; return
    pic = hashlib.md5(dr.fb).hexdigest()[:8]; n["new pictures"] += pic not in FB; FB[pic] = dr.fb

    def leaf(pat, u, a):
        global dr
        n["sounds"] += 1; c["n"] += 1
        if not a or not a[0]: n["no derail"] += 1; return c["n"] >= 9 and not c["can"]
        i, k = E.add(a[1])
        if i < 0: return False
        can = look(i, k, pic, int(a[0] > 0x1D4000)); E.d.fe_drop(i); ends[a[0]] += 1; sts[k] += 1; J.append([a[0], k, pat])
        if can: c["can"] += 1; n["state can hit"] += 1; want[min(abs(a[0] - e) for e in can)] += 1
        if a[0] in can:
            n["PREDICTED"] += 1; r = dict(want=pic, head=F.HTAG, end=hex(a[0]), st=k, pred=can[a[0]], other={}); ok = [s1]
            for s in OTH:
                BS[s] = base_d(s, pl["d"]); b = sound(s, BS[s], u, ln)
                if not b or not b[0]: r["other"][s] = None; continue
                i, k2 = E.add(b[1]); hit = look(i, k2, pic, int(b[0] > 0x1D4000)).get(b[0]) if i >= 0 else None
                if i >= 0: E.d.fe_drop(i)
                r["other"][s] = [hex(b[0]), k2, hit]; ok += [s] * bool(hit)
            n[f"predicted in {len(ok)}"] += 1
            if len(ok) >= int(os.environ.get("CS_NEED", "2")):
                if dr is None: dr = S.Con(s1, True)
                good = []
                for s in ok:
                    BS[s] = base_d(s, pl["d"]); dr.set(s); q = dr.play(BS[s], H0 + u, HEAD + ln - 2, cap=90, long=40)
                    r[s] = q and {z: q[z] for z in ("end", "pic", "changed", "flags", "stars", "alive", "vi", "poll", "wr")}
                    if q and q["changed"] and q["alive"]: good.append(s)
                    elif s == s1: break
                n[f"ALIVE HIT in {len(good)}"] += 1
                print("GOOD" if len(good) > 1 else "PLAY", len(good), json.dumps({z: v for z, v in r.items() if z != "other"}), pat, flush=True)
            log.write(json.dumps(dict(**r, late=pat, plan=dict(plan=pl, r0=j["r0"], cam=j["cam"]), tail=[f"{v:08x}" for v in u])) + "\n"); log.flush()
        return c["n"] >= 9 and not c["can"]

    if walk(t, ln - 13, ln - 8, leaf) is None: n["stopped"] += 1
    if J: open(D / "joint" / f"{s1}.{seed}.jsonl", "a").write(json.dumps(dict(d=pl["d"], pic=pic, r0=j["r0"], cam=j["cam"], cu=pl["cu"], early=pl["early"], late=pl["late"], fam=j["fam"], s=J)) + "\n")


def walk(t, lo, hi, leaf, most=160, gap=2):
    p, cnt, ln = w.m, [0], len(t); w.load(B1); p.movie(H0 + t + [R] * 400); v = p.vi
    while p.polls < HEAD + lo:
        p.frame()
        if p.vi > v + 4 * (lo + 10) + 60: return None

    def go(st, k, u, pat, here):
        if cnt[0] >= most or time.time() - t0 > secs: return True
        for press in ((0, 1) if rng.random() < .5 else (1, 0)):
            if press and pat and pat[-1] > k - gap: continue
            u2 = list(u)
            if press: u2[k] |= CD << 16
            if not here: w.load(st)
            here = False; p.movie(H0 + u2 + [R] * 400)
            if k == hi:
                cnt[0] += 1
                if leaf(pat + [k] * press, u2, end(ln, 16)): return True
                continue
            v = p.vi; p.dma_log(True)
            while p.polls < HEAD + k + 1 and p.vi < v + 12: p.frame()
            if p.polls < HEAD + k + 1 or any(x[4] == 255 for x in p.dma_log(True)): n["early or stopped"] += 1; continue
            if go(w.save(), k + 1, u2, pat + [k] * press, True): return True
        return False
    return go(w.save(), lo, t, [], True), cnt[0]


say = 0
while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time(); print(round(say - t0), dict(n), "distance", sorted(want.items())[:4], "ends", len(ends), "states", [(k[:4], v) for k, v in sts.most_common(5)], flush=True)
    variant()
print("RESULT", seed, dict(n), sorted(want.items())[:9], flush=True)