"""S-11, RESEARCH ONLY (forced byte, L2): Bowser 3 after the stage select, searched stage by stage around v3's own input.
    python scripts/ss_fight.py near                                  makes runs/ss/near.pkl (Mario about to get control)
    python scripts/ss_fight.py work <stage 0-7> <seed> <seconds>     -> runs/ss/f<stage>.<seed>.pkl
    python scripts/ss_fight.py all <seconds> <procs> [first stage]   driver"""
import glob, os, pickle, random, subprocess, sys, time
if os.environ.get('SS_SET'): import ss_ii8                         # both interpreters (ii, ii8), first of all
from ss_world import *
GOAL = [("act", 0x390), ("hp", 2), ("act", 0x390), ("hp", 1), ("act", 0x390), ("hp", 0), ("act", 0x20001306), ("act", 0x1909)]
#       v3 polls after control at which these happen (from runs/ss/ref.json); the throw ends are found by "ref2"
REF = [38, 123, 181, 277, 324, 418, 580, 864]
TAG = os.environ.get("SS_TAG", "f")
def near(src):
    """from POWER-ON with the list of a checked hit (runs/ss/chk/<k>.json): no forced write"""
    e = [int(v, 16) for v in json.load(open(src))["input"]]; old = n64.DLL; n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"; m = N64(); m.movie(e + [0x00100000] * 9000)
    while m.s16(F) != 4 and m.vi < 6000: m.frame()
    st = m.save(); p0 = m.polls; e = (e + [0x00100000] * 900)[:p0]; print("select open", m.vi, p0, m.s16(F))
    pre = e[:p0] + SEL + [0] * 100 + [pad(A) if i % 2 else pad(B) for i in range(3000)]
    m.load(st); m.movie(pre)
    while not (m.polls > 2500 and m.u32(G + 12) == 0xc400201): m.frame()
    c, v = m.polls, m.vi
    m.load(st); m.movie(pre); m.frame(v - 8 - m.vi)
    pickle.dump(dict(state=m.save(), c=c, pre=pre[:c], b=bowser(m)), open(O / f"near.{TAG}.pkl", "wb")); print("control", v, c, "state at", m.vi, m.polls)
def mutate(r, seg):
    q = [list(x) for x in seg]
    for _ in range(r.choice((0, 1, 1, 2, 2, 3, 4))):
        k, i = r.random(), r.randrange(len(q))
        if k < .3: q.insert(i, list(q[i]))
        elif k < .5 and len(q) > 5: del q[i]
        elif k < .85:
            d, n = r.randint(-7000, 7000) if r.random() < .6 else r.randint(-1200, 1200), r.randint(1, 25)
            for j in range(i, min(len(q), i + n)): q[j][2] = q[j][2] + d & 0xFFFF
        elif k < .88: q[i][1] = 0 if q[i][1] else 64
        elif k < .96: q[i][0] ^= r.choice((A, B, B))
        else: j = r.randrange(len(q)); q[i], q[j] = q[j], q[i]
    return q
BOMBS = [(-2122, -2912), (-3362, 1121), (0, 3584), (3363, 1121), (2123, -2912)]
TAIL = {}
def tail(m):
    P = sym("gObjectPool"); BEH = 0x80000000 | (m.u32(sym("sSegmentTable") + 0x13 * 4) + (sym("bhvBowserTailAnchor") & 0xFFFFFF))
    return next(P + i * 0x260 for i in range(240) if m.s16(P + i * 0x260 + 0x74) and m.u32(P + i * 0x260 + 0x20C) == BEH)
def rel(m, b):
    """Mario in Bowser's frame (behind him = negative z) and his yaw against Bowser's"""
    import math
    dx, dz, y = m.f32(G + 0x3C) - m.f32(b + 0xA0), m.f32(G + 0x44) - m.f32(b + 0xA8), m.u32(b + 0xD4) & 0xFFFF
    s_, c_ = math.sin(y * math.pi / 32768), math.cos(y * math.pi / 32768)
    return dx * c_ - dz * s_, dx * s_ + dz * c_, (m.s16(G + 0x2E) - y) & 0xFFFF
def partial(m, b, stage):
    if stage in (1, 3, 5): return 1e8 if m.u32(b + 0x14C) in (1,) and m.u32(G + 12) in (0x390, 0x391) else min(((m.f32(b + 0xA0) - x) ** 2 + (m.f32(b + 0xA8) - z) ** 2) ** .5 for x, z in BOMBS)
    if stage in (0, 2, 4):
        t = TAIL.get("a") or TAIL.setdefault("a", tail(m)); a = m.u32(G + 12)
        return sum((m.f32(G + 0x3C + k) - m.f32(t + 0xA0 + k)) ** 2 for k in (0, 4, 8)) ** .5 - (60 if a in (0x800380, 0x188088a, 0x880456, 0x18008ac) else 0)
    if stage == 6: return ((m.f32(G + 0x3C) - m.f32(b + 0xA0)) ** 2 + (m.f32(G + 0x44) - m.f32(b + 0xA8)) ** 2) ** .5
    return (m.f32(G + 0x3C) ** 2 + m.f32(G + 0x44) ** 2) ** .5
def work(stage, seed, secs):
    N = pickle.load(open(O / f"near.{TAG}.pkl", "rb")); c, b = N["c"], N["b"]; r = random.Random(1000 * stage + seed)
    WL = json.load(open(O / "world.json")); W = lambda k: WL["w"][k - WL["start"]] if k < 5257 else [0, 0, 0]
    if stage == 0: par = [dict(state=N["state"], inp=N["pre"][:c - 1], v3=CTL - 1, poll=c)]
    else: par = pickle.load(open(O / f"{TAG}{stage - 1}.best.pkl", "rb"))
    kind, want = GOAL[stage]; m = N64(); t0 = time.time(); out = {}; tries = 0; pool = []; near_ = []
    lim = REF[stage] - (REF[stage - 1] if stage else 0)
    while time.time() - t0 < secs:
        if tries < len(par) and seed == 1: p, seg = par[tries], [list(W(k)) for k in range(par[tries]["v3"], par[tries]["v3"] + lim + 80)]
        else:
            if pool and r.random() < .5: p, src = r.choice(pool[:6])
            elif near_ and r.random() < .7: _, p, src = near_[min(len(near_) - 1, int(r.expovariate(.5)))]
            else: p = par[min(len(par) - 1, int(r.expovariate(.4)))]; src = [W(k) for k in range(p["v3"], p["v3"] + lim + 80)]
            seg = mutate(r, src)
        tries += 1; m.load(p["state"]); inp = list(p["inp"])[:max(m.polls, len(p["inp"]))]; m.movie(inp + [0] * 8); base = len(inp)
        best = min([x["poll"] for x in out.values()] or [10 ** 6]); part = 1e9; h0 = m.u32(b + 0x184)
        end = min(base + lim + (12 if stage in (0, 2, 4) else 45), best + 12)
        while m.polls < end:
            if m.polls >= len(inp):
                k = len(inp) - base; inp.append(conv(seg[k] if k < len(seg) else [0, 0, 0], cam(m))); m.movie(inp + [0] * 4)
            m.frame()
            if m.s16(LV) != 34: break
            h, a = m.u32(b + 0x184), m.u32(G + 12); part = min(part, partial(m, b, stage))
            if h != h0 and kind != "hp" or kind == "hp" and h < want: break
            if (a if kind == "act" else h) == want:
                n = m.polls; key = (n, round(m.f32(G + 0x3C)), round(m.f32(G + 0x44)), m.s16(G + 0x2E) >> 6, round(m.f32(b + 0xA0)), round(m.f32(b + 0xA8)))
                if key not in out:
                    out[key] = dict(state=m.save(), inp=inp[:n], poll=n, vi=m.vi, v3=CTL + REF[stage], key=key); pool.append((p, seg)); pool.sort(key=lambda z: len(z[0]["inp"]))
                    if len(out) > 14: out.pop(max(out))
                break
        near_.append((part, p, seg)); near_.sort(key=lambda z: z[0]); del near_[12:]
    o = sorted(out.values(), key=lambda x: x["poll"])
    pickle.dump(o, open(O / f"{TAG}{stage}.{seed}.pkl", "wb")); print("stage", stage, "seed", seed, "tries", tries, "partial", [round(z[0]) for z in near_[:2]], "found", len(o), "best", [x["key"] for x in o[:2]], flush=True)
def drive(secs, procs, first):
    for k in range(first, len(GOAL)):
        ps = [subprocess.Popen([sys.executable, __file__, "work", str(k), str(z), str(secs)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for z in range(1, procs + 1)]
        txt = [p.communicate()[0] for p in ps]; bad = [t for t in txt if "found" not in t]
        al = [x for z in range(1, procs + 1) for x in pickle.load(open(O / f"{TAG}{k}.{z}.pkl", "rb"))] if not bad else []
        al.sort(key=lambda x: x["poll"]); c = pickle.load(open(O / f"near.{TAG}.pkl", "rb"))["c"]
        print("stage", k, GOAL[k], "v3 rel", REF[k], "ours rel", [x["poll"] - c for x in al[:12]], "tries", sum(int(t.split("tries ")[1].split()[0]) for t in txt if "tries " in t), bad[:1], flush=True)
        if not al: return
        pickle.dump(al[:12], open(O / f"{TAG}{k}.best.pkl", "wb"))
        for f in glob.glob(str(O / f"{TAG}{k}.*.pkl")):
            if "best" not in f: os.remove(f)
if __name__ == "__main__":
    if sys.argv[1] == "near": near(sys.argv[2])
    elif sys.argv[1] == "work": work(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    else: drive(float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0)
