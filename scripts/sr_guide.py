"""S-19 step 3, guided search for camera places whose glitch picture makes the wanted write, in the console model cm behind the cs head (movement kind of console_run_3). SEARCH ONLY: states and RAM writes for drawing (rf_render.py), offline RSP model (L2).
Method of ss_guide.py (S-11): the written address moves smoothly with the camera place, so take pictures that write near the target and change their C presses a little. Camera places come from the emulator (rf_multi.py), pictures from one template.
    python scripts/sr_guide.py <seconds> <seed> [states 25] [limit .0002]     -> runs/sr/places.<seed>.jsonl, runs/sr/leads.<seed>.json"""
import math, random, struct, time
from sr_lib import *
import rf_render as Q
from sr_cam import Cam
from sr_bank import Bank
from rf_render import KINDS, LK
from fast_lib import R
secs, seed = float(sys.argv[1]), int(sys.argv[2]); ns, lim = int(sys.argv[3]) if len(sys.argv) > 3 else 25, float(sys.argv[4]) if len(sys.argv) > 4 else 2e-4
rng, w, E, BASE = random.Random(seed), L.World(), evaluator(), L.F.BASE; PR, S, X, SX, N = pairs(E, ns, lim); W = {(k, e): v for _, k, en in PR for e, v in en.items()}; ID = {k: i for i, k, _ in PR}; EN = {k: en for _, k, en in PR[:4]}              # neighbouring places behave alike in nearly all states: search with 4, test a place with all
ALL = sorted(X); FULLID = dict(ID)                                   # places are also tested with every state and end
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
pl = dict(RW[0]["plan"]); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}; w.m.dma_log(False); cm = Cam(); bank = Bank(300000, seed, cm)
print("template", q["pic"], "pairs", len(W), "weight", round(sum(W.values()), 3), flush=True)
LEADS, had, CELL, VIS = {}, set(), collections.Counter(), collections.Counter()      # CELL: leads per written address, VIS: pictures drawn from it


def cost(d):
    """the low half of the address is a sum of pixels: one step of red = 0x800, green = 0x40, four of blue = 8. Colour steps still missing"""
    a = round(d / 0x800); r = d - 0x800 * a; b = round(r / 0x40); return min(abs(a) + abs(b) + 3 * abs(r - 0x40 * b) / 8, abs(a) + 40)


def lead(t, d, cam, r0, st, end, P=None, gen=0):
    k = (t, st, end, d, r0, str(sorted(cam.items())))
    if k in had or (st, end) not in W or st not in EN or CELL[k[:4]] >= 8: return
    CELL[k[:4]] += 1
    had.add(k); LEADS[k] = dict(t=t, d=d, cam=cam, r0=r0, st=st, end=end, P=P, w=W[st, end], n=0, near=0, best=cost(d), gen=gen)


for l in open(D / "seeds.jsonl"):
    if l.endswith("\n"):
        j = json.loads(l)
        if rng.random() < .8: lead(j["t"], j["d"], {int(a): b for a, b in j["cam"].items()}, j["r0"], j["st"], j["end"])
for h in glob.glob(str(D / "leads.*.json")):                          # good leads of earlier guides
    try: old = json.load(open(h))
    except ValueError: continue
    for j in old:
        if cost(j["d"]) <= 14 and rng.random() < .8: lead(j["t"], j["d"], {int(a): b for a, b in j["cam"].items()}, j["r0"], j["st"], j["end"])
print("leads", len(LEADS), {t: sum(v["t"] == t for v in LEADS.values()) for t in "AaM"}, flush=True)
fpos, PL, PICS = {}, {}, collections.Counter()


def score(p):
    return {"A": 1, "a": .6, "M": 6}[p["t"]] * (X[p["end"]] / N) ** .7 * (S[p["st"]] / N) ** .3 * (1 + 60 * p["near"] / (p["n"] + 12)) / (1 + min(cost(p["d"]), p["best"]) / 3) ** 1.6 / (1 + p["n"] / 80) / (1 + VIS[p["t"], p["st"], p["end"], p["d"]] / 250) / (1 + VIS[p["st"], p["end"]] / 3000) ** .5 / (1 + VIS[p["end"]] / 1500) / (1 + 1.5 * len(PL.get(p["end"], ())))


def mutate(cam):
    c = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 2, 3))):
        z, ks = rng.random(), sorted(c); k = rng.choice(ks) if ks else None
        if k and z < .5: v = c.pop(k); c[min(2235, max(2192, k + rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))))] = v
        elif z < .8:                                                 # a pair left / right moves the camera a little and back
            a = rng.randint(2192, 2232); b = a + rng.randint(1, 5)
            if a not in c and b not in c: v = rng.choice((1, 2)); c[a], c[b] = v, 3 - v
        elif k and z < .88: c.pop(k)
        elif k and z < .92: c[k] = rng.choice((1, 2, 4))
        else: c.setdefault(rng.randint(2192, 2234), rng.choice((1, 2, 4, 4, 8)))
    return c


out = open(D / f"places.{seed}.jsonl", "a"); t0, say, n, lap, SEENP, hitp = time.time(), 0, collections.Counter(), collections.Counter(), {}, set()


dist = lambda a, b: math.dist(struct.unpack(">3f", a), struct.unpack(">3f", b))


def fresh():
    c, q = {}, 2192 + rng.randint(0, 7)
    while q < 2235: c[q] = rng.choice((1, 2)); q += rng.randint(2, 9)
    return c


def place(c, r0):
    P = cm.at(c, r0); return P and struct.pack(">3f", *P)


while time.time() - t0 < secs:
    if time.time() - say > 45:
        say = time.time(); LEADS = dict(sorted(LEADS.items(), key=lambda kv: -score(kv[1]))[:3000]); top = list(LEADS.values())[:5]
        for h in glob.glob(str(D / "places.*.jsonl")):
            with open(h, "rb") as f:
                f.seek(fpos.get(h, 0))
                for l in f:
                    if not l.endswith(b"\n"): break
                    fpos[h] = fpos.get(h, 0) + len(l); j = json.loads(l)
                    for c in j["hits"]: PL.setdefault(int(c[0], 16), set()).add(j["pic"])
        json.dump([{a: b for a, b in v.items() if a != "P"} for v in list(LEADS.values())[:300]], open(D / f"leads.{seed}.json", "w"))
        print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, "leads", len(LEADS), "top", [(p["t"], hex(p["d"]), p["gen"], p["n"], p["near"], "%.4f" % p["w"], hex(p["end"])[-4:]) for p in top], flush=True)
    ks = sorted(LEADS, key=lambda k: -score(LEADS[k]))[:60]; p = LEADS[ks[min(len(ks) - 1, int(rng.expovariate(1 / 10)))]]; t = time.time(); u = []
    if any(b not in (1, 2) for b in p["cam"].values()): p["n"] += 10000; n["other buttons"] += 1; continue
    if p["P"] is None: p["P"] = place(p["cam"], p["r0"]); n["parents"] += 1
    wild = rng.random() < .05; q0 = rng.randint(2206, 2236) if wild else min(2236, max(2206, p["r0"] + rng.choice((0, 0, 0, 0, 0, 0, -1, 1, -2, 2, -3, 3)))); x0, _, z0 = struct.unpack(">3f", p["P"])      # wild: anywhere, all ends
    I = [rng.randrange(300000) for _ in range(40)] if wild else list(bank.near(x0, z0, q0, rng.choice((6, 12, 25, 50, 100)))); rng.shuffle(I); y0 = bank.y(q0)
    for i in I[:200]:
        P = struct.pack(">3f", float(bank.P[q0][0][i]), y0, float(bank.P[q0][1][i]))
        if P not in SEENP: SEENP[P] = 1; u.append((q0, bank.cam(i, q0), P))
        if len(u) >= 24: break
    lap["walk"] += time.time() - t; t = time.time()
    if not u: p["n"] += 5; n["empty"] += 1; continue
    fb = [full(s) for s in Q.quick(r, [y[2] for y in u])]; n["pictures"] += len(u); p["n"] += len(u); VIS[p["t"], p["st"], p["end"], p["d"]] += len(u); VIS[p["st"], p["end"]] += len(u); VIS[p["end"]] += len(u); lap["draw"] += time.time() - t; t = time.time()
    todo = {}                                                        # state -> ends: the parent's row and column and some others
    for k, en in EN.items():
        todo[k] = sorted(en) if wild else sorted({e for e in en if (abs(e - p["end"]) <= 16 or rng.random() < .08) and k == p["st"] or e == p["end"] and rng.random() < .3})
    for k, es in todo.items():
        if not es: continue
        n["eval"] += len(es) * len(u)
        for x in writes(E, [ID[k]], fb, es):
            for T, d in fits(x):
                y = u[x[1]]
                if abs(d) < 0x4000:
                    lead(T, d, y[1], y[0], k, x[2], y[2], p["gen"] + 1); n[T] += 1
                    if (T, k, x[2]) == (p["t"], p["st"], p["end"]) and d != p["d"]: p["near"] += 1; p["best"] = min(p["best"], cost(d))
                    n[T + " < 0x80"] += abs(d) < 0x80
                if d == 0 and (y[2], T) not in hitp:
                    hitp.add((y[2], T)); s2 = r.many([y[2]] * 2)[1]; f2 = full(s2); same = f2 == fb[x[1]]; H = []
                    for k2, i2 in ID.items():
                        for z in writes(E, [i2], [f2], ALL):
                            for T2, d2 in fits(z):
                                if d2 == 0: H.append([hex(z[2]), k2, T2, z[4], round(W.get((k2, z[2]), 0), 5)])
                    n["PLACE " + T if H else "lost on second drawing"] += 1
                    PICS[Q.pic(s2)] += 1
                    if H and PICS[Q.pic(s2)] <= 25:
                        H.sort(key=lambda h: -h[4]); pot = sum(h[4] for h in H)
                        out.write(json.dumps(dict(pic=Q.pic(s2), t=T, r0=y[0], cam={str(a): b for a, b in sorted(y[1].items())}, P=y[2].hex(), hits=H, pot=pot, same=same, gen=p["gen"] + 1, fam=KINDS[0], fb=zlib.compress(f2, 9).hex())) + "\n"); out.flush()
                        print("PLACE", sorted({h[2] for h in H}), Q.pic(s2), "pot %.5f" % pot, len(H), sorted({h[0][-4:] for h in H})[:9], "gen", p["gen"] + 1, flush=True)
    lap["offline"] += time.time() - t
print("RESULT", seed, dict(n), {k: round(v) for k, v in lap.items()})
