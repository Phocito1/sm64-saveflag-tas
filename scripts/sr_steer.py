"""S-19 step 4: play the places of sr_guide.py with real input in the console model cm and steer the sound until the list end and RSP state fit. SEARCH ONLY (states, L2; no RAM write). From cs_steer3.py (S-17): movement of the cs family behind head 1.14,
idle polls (delay) at poll 2188, late C-down patterns as a tree of states. A sound that the offline model calls a hit is played with real pictures in cm0; if the stage select opens and the game lives, in the other phases of S-16 too.
    RF_HEAD=1.14 python scripts/sr_steer.py <seconds> <seed> [pictures, comma separated]     -> runs/sr/hits.<seed>.jsonl, runs/sr/joint/cm0.<seed>.jsonl, runs/sr/cases.<seed>.jsonl"""
import collections, glob, hashlib, json, os, random, sys, time, zlib
os.environ.setdefault("RF_HEAD", "1.14")
import cs_lib as S
from cs_lib import F, n64, sym
import sr_lib as Z
from sr_lib import L, D
from sr_bases import PH
from n64 import CD, CU
from fast_plans import first
S.D = D; secs, seed, only = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(",") if len(sys.argv) > 3 else None; s1 = "cm0"
R, T, FILE, AU, DBG = S.R, sym("gGlobalTimer"), sym("gCurrSaveFileNum"), sym("sAudioEnabled"), 0x8032D58C
t0, rng, n, E = time.time(), random.Random(seed), collections.Counter(), Z.evaluator()
HEAD0, HH = F.HEAD, F.H0; HEAD, H0 = HEAD0, HH; STAND = 2188; DS = list(range(0, int(os.environ.get("SR_DMAX", "60")) + 1, 3))       # with other delays another framebuffer is the one the glitch reads: 0 of 60 pictures could hit
FAM = "-4_2236_8_5960_-3410000.0"


class Mover(L.World):
    def __init__(self):
        n64.DLL = n64.ROOT / "external/ac/plain_rr.dll"
        self.g = L.Gen(); self.plain, self.m, self.n = self.g.t.m, None, 0


def famof(q): return "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))


SRC, FB, pos = {}, {}, {}
PLANS = [q for p in glob.glob("runs/fast/plans.*.jsonl") for l in open(p) for q in json.loads(l)["plans"] if famof(q) == FAM]
USE = collections.defaultdict(lambda: collections.Counter())                    # picture of the place -> what happened


DST = collections.defaultdict(list)                         # delay -> best stability (0..4) of its movements
YD = {}                                                    # (camera, delay) -> sounds, sounds with a list end at most 16 bytes off


def sync():
    """places and results of all processes"""
    global told
    told = time.time()
    for g in glob.glob(str(D / "places.*.jsonl")) + glob.glob(str(D / "cases.*.jsonl")):
        with open(g, "rb") as h:
            h.seek(pos.get(g, 0))
            for l in h:
                if not l.endswith(b"\n"): break
                pos[g] = pos.get(g, 0) + len(l); q = json.loads(l)
                if "case" in q:
                    c = USE[q["pic"]]; c["cases"] += 1; c["sounds"] += q["sounds"]; c["can"] += q["can"]; c["hits"] += q["hits"]; c["live"] += q["live"]; c["bad"] += not q["pot"]
                    if q.get("stab"): DST[q["d"]].append(max(q["stab"]))
                    if q.get("cam") and q["sounds"]: y = YD.setdefault((q["r0"], str(q["cam"]), q["d"]), [0, 0.0, q["pic"]]); y[0] += q["sounds"]; y[1] += q["near"]
                    continue
                if only and q["pic"] not in only: continue
                SRC[q["pic"], q["r0"], str(q["cam"])] = q


def value(q):
    c = USE[q["pic"]]
    if c["bad"] >= 8 and not c["can"]: return 0
    return q["pot"] / (1 + c["sounds"] * q["pot"] * 2 + c["cases"] / 40) / (1 + max(0, c["hits"] - 3 * c["live"])) + 1e-9


sync(); print("places", len(SRC), "plans", len(PLANS), flush=True)
mv = Mover(); w = S.Con(s1); dr = None; BS, B1, BD = {}, None, collections.OrderedDict(); B0 = {}
print("ready", round(time.time() - t0), flush=True)
ENDS = [list(range(0x1D1B80, 0x1D2400, 8)), list(range(0x1D4F00, 0x1D5900, 8))]; SEEN, ends, sts, want = {}, collections.Counter(), collections.Counter(), collections.Counter()
PR, _, XE, _, _ = Z.pairs(E, 40); POT = {}
log, cases = open(D / f"hits.{seed}.jsonl", "a"), open(D / f"cases.{seed}.jsonl", "a")


def base_d(s, d):
    """State before the glitch input behind the head with d idle polls, in setting s"""
    if (s, d) not in BD:
        f, g0 = D / "base" / f"d_{F.HTAG}_{s}_{d}.z", n64.ROOT / "runs/cs/base" / f"d_{F.HTAG}_{s}_{d}.z"
        if not f.exists() and g0.exists(): f = g0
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
    """{list end: target} of the offline model for this sound state and picture"""
    if (k, pic, buf) not in SEEN:
        f = D / "jstates" / f"{k}.z"
        if not f.exists() and not (Z.CS / "jstates" / f"{k}.z").exists(): f.write_bytes(E.dump(i))
        SEEN[k, pic, buf] = {x[2]: t for x in Z.writes(E, [i], [FB[pic]], ENDS[buf], 1, Z.TM, Z.TA + 8) for t, d in Z.fits(x) if d == 0}
    return SEEN[k, pic, buf]


def potential(pic):
    """chance per sound that a common state and list end hit with this picture"""
    if pic not in POT: POT[pic] = sum(en.get(x[2], 0) for i, k, en in PR for x in Z.writes(E, [i], [FB[pic]], sorted(en), 1, Z.TM, Z.TA + 8) for t, d in Z.fits(x) if d == 0)
    return POT[pic]


def end(ln, frames):
    """On to the first long DMA -> (list end, snapshot of the frame start) or None"""
    p = w.m; p.dma_log(True)
    for _ in range(frames):
        pre = (p.rdram(), p.rsp_mem(), p.read(p.u32(sym("gAudioTask")), 0x50)); p.frame()
        for x in p.dma_log(True):
            if x[4] == 255: return (x[1] if x[2] == 0x380 and not x[0] else 0), pre
        if p.polls > HEAD + ln + 3: break


def sound(setting, st, u, ln):
    """(end, snapshot) of tail u in a setting"""
    w.set(setting); w.load(st); p = w.m; p.movie(H0 + u + [R] * 400)
    while p.polls < HEAD + ln - 12: p.frame()
    a = end(ln, 60); w.set(s1)
    return a


def final(st, e, ln, watch=700):
    """Real pictures from state st, on until the stage select has been open for 200 VI, the game stands still for 60, or watch VI after the derail"""
    m = dr.m; dr.load(st); m.movie(e + [R] * 6000); m.dma_log(True); bad, wr, odd, first, sel, last, since, byte, v0, pol = {}, [], [], None, None, None, m.vi, [], m.vi, None
    while True:
        m.frame()
        for x in m.dma_log(True):
            if x[4] and x[7] not in bad and (first or x[4] == 255):
                if not first: first, pol = m.vi, m.polls
                bad[x[7]] = len(bad); odd.append([hex(x[1]), x[4], m.vi - first])
            if x[0] and x[7] in bad and not 0x1C1000 <= x[1] < 0x201000 and len(wr) < 12: wr.append([hex(x[1]), x[3] + 8, x[4], bad[x[7]]])
        if not first:
            if m.polls > ln + 60 or m.vi > v0 + 900: return None
            continue
        t = m.u32(T); b = (m.u8(DBG), m.u8(AU)); sel = sel or (m.vi if m.s16(FILE) == 4 else None)
        if not byte or byte[-1][1:] != b: byte.append((m.vi - first, *b)); byte = byte[:6]
        if t != last: last, since = t, m.vi
        if m.vi - since >= 60 or m.vi > first + watch or sel and m.vi > sel + 200: break
        if not any(q[1] for q in byte) and m.vi > first + 90: break
    return dict(end=odd[0][0], vi=first, poll=pol, wr=wr, odd=odd[1:5], byte=byte, select=sel, alive=m.vi - since < 60, vi2=m.vi)


def variant():
    if time.time() - told > 40: sync()
    J = [j for j in SRC.values() if value(j) > 0]
    if not J: time.sleep(10); n["no place"] += 1; return
    best = sorted(J, key=lambda j: -value(j) * rng.uniform(.3, 1))[:4]; j = rng.choice(best)
    pl = dict(rng.choice(PLANS)); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"]); free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    k = rng.randint(max(0, total - 7), min(total, 4, len(free))); pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
    pl["cu"] = rng.randint(j["r0"] - 2190 + 2, 51) if rng.random() < .3 else 0; pl["d"] = rng.choices(DS, [((sum(max(0, v) for v in DST[d]) + 3) / (len(DST[d]) + 1)) ** 2 for d in DS])[0]; n["variants"] += 1
    good = [k for k in YD if YD[k][1] > 0 and k[2] in DS and (YD[k][2], k[0], k[1]) in SRC]
    if good and rng.random() < .6: k = max(good, key=lambda k: (YD[k][1] + .3) / (YD[k][0] + 90) / (1 + YD[k][0] / 1500) * rng.uniform(.3, 1)); j, pl["d"] = SRC[YD[k][2], k[0], k[1]], k[2]; n["again"] += 1
    a, pl["cd"] = j["r0"] - 2190 + 3, []                          # C-down presses while R already holds the camera: other lists, same picture
    if rng.random() < .05:                                       # 1 of 20 such plays derailed at the right poll: rarely
        for x in sorted(rng.sample(range(a, 46), min(rng.randint(1, 3), 46 - a))):
            if not pl["cd"] or x > pl["cd"][-1] + 1: pl["cd"].append(x)
    c = dict(cd=pl["cd"], cam=j["cam"], near=0, sounds=0, can=0, hits=0, live=0, pot=0); why = play_case(j, pl, c)
    cases.write(json.dumps(dict(case=why, pic=j["pic"], r0=j["r0"], d=pl["d"], cu=pl["cu"], **c)) + "\n"); cases.flush(); n[why] += 1


def play_case(j, pl, c):
    global dr
    kick = 0 if pl["xs"][1] <= -79900 else 1; x = mv.make(pl, j["r0"], kick, {int(k): v for k, v in j["cam"].items()})
    if not x: return "missed"
    t = [int(v, 16) for v in x[0]]
    if pl["cu"]: t[pl["cu"]] |= CU << 16
    for x in pl["cd"]: t[x] |= CD << 16
    delay(pl["d"]); ln, J = len(t), []
    if dr is None: dr = S.Con(s1, True)
    dr.set(s1)
    if not dr.play(B1, H0 + t, HEAD + ln - 2, cap=1): return "no picture"
    fb = Z.full(dr.fb[640 * Z.ROW0:640 * Z.ROW1]); pic = hashlib.md5(fb).hexdigest()[:8]; FB[pic] = dr.fb; n["same picture"] += fb == Z.full(zlib.decompress(bytes.fromhex(j["fb"]))[640 * Z.ROW0:640 * Z.ROW1]); c["pot"] = potential(pic)
    if c["pot"] < 2e-5: return "picture cannot hit"

    def leaf(pat, u, a):
        n["sounds"] += 1; c["sounds"] += 1
        if not a or not a[0]: n["no derail"] += 1; return c["sounds"] >= 9 and not c["can"]
        i, k = E.add(a[1])
        if i < 0: return False
        can = look(i, k, pic, int(a[0] > 0x1D4000)); E.d.fe_drop(i); ends[a[0]] += 1; sts[k] += 1; J.append([a[0], k, pat])
        if can: c["can"] += 1; n["state can hit"] += 1; q = min(abs(a[0] - e) for e in can); want[q] += 1; c["near"] += q <= 16
        if a[0] in can:
            n["PREDICTED"] += 1; q = final(base_d(s1, pl["d"]), H0 + u, HEAD + ln); r = dict(pic=pic, place=j["pic"], head=F.HTAG, end=hex(a[0]), st=k, target=can[a[0]], cm0=q); good = []
            wrote = bool(q) and any(b[1] for b in q["byte"]); n["wrote the byte"] += wrote; c["hits"] += wrote; n["mute"] += can[a[0]] == "M"
            if wrote and q["select"] and q["alive"]:
                c["live"] += 1; n["SELECT AND ALIVE"] += 1; good = [s1]
                for s in PH[1:]:
                    dr.set(s); r[s] = q2 = final(base_d(s, pl["d"]), H0 + u, HEAD + ln)
                    if q2 and q2["select"] and q2["alive"]: good.append(s)
                    if len(r) > 14 and len(good) < 2: break
                dr.set(s1); n[f"good in {len(good)}"] += 1
            r["good"] = good; print("GOOD" if good else "PLAY", len(good), "of 12", json.dumps(r), pat, flush=True)
            log.write(json.dumps(dict(**r, late=pat, plan=dict(plan=pl, r0=j["r0"], cam=j["cam"]), tail=[f"{v:08x}" for v in u])) + "\n"); log.flush()
        return c["sounds"] >= 9 and not c["can"]

    c["stab"] = []                                               # is the list end of this movement the same at other phases? two sounds, four phases
    for q in ((), (55,)):
        u = list(t)
        for x in q: u[x] |= CD << 16
        v = [sound(s, base_d(s, pl["d"]), u, ln) for s in (s1, "cm30", "cm1435", "cm1450", "cm1099")]; v = [a and a[0] for a in v]; c["stab"].append(sum(a == v[0] for a in v[1:]) if v[0] else -1)
        if q and max(c["stab"]) < 3: return "unstable"
    r = walk(t, ln - 15, ln - 7, leaf)
    if J: open(D / "joint" / f"{s1}.{seed}.jsonl", "a").write(json.dumps(dict(d=pl["d"], pic=pic, r0=j["r0"], cam=j["cam"], cu=pl["cu"], early=pl["early"], late=pl["late"], fam=FAM, s=J)) + "\n")
    return "stopped" if r is None else "played"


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
        say = time.time(); print(round(say - t0), dict(n), "distance", sorted(want.items())[:4], "ends", len(ends), "states", len(sts), "places", len(SRC), flush=True)
    variant()
print("RESULT", seed, dict(n), sorted(want.items())[:9], flush=True)
