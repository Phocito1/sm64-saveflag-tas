"""S-10: push one place for the debug byte (stage select). Copy of the wide mode of scripts/fast_push.py (S-01) with another target. SEARCH ONLY (L2), save states of an input-only run.
    python scripts/bs_push.py <seconds> <seed> <picture> <near list end>      -> runs/bs/push.<seed>.jsonl
The write must start at one of STARTS. A hit is played with real pictures: does the byte change in RDRAM, does the CPU see it, does the stage select open (file number 4)?"""
import collections, ctypes as C, glob, itertools, json, random, sys, time, zlib
import fast_lib as L
from n64 import CD, sym
L_DLL = "external/bs/bs_eval2.dll"
STARTS = [0x32D588]
secs, seed, pic, near = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4], 16)
D, t0, rng = L.P.ROOT / "runs/fast", time.time(), random.Random(seed)
w, n = L.World(), collections.Counter()
E = L.Eval.__new__(L.Eval); L.P.DLL = L_DLL; E.ev = L.P.Eval(); E.d = E.ev.d
E.ev.add(*L.P_first())
def cells(ids, fbs, ends, th):
    o = (C.c_uint32 * (13 * 500))()
    k = E.d.bs_cells((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), (C.c_uint32 * len(STARTS))(*STARTS), len(STARTS), 64, 30000, o, 500, th)
    return [tuple(o[13 * j:13 * j + 13]) for j in range(min(k, 500))]
log = open(L.P.ROOT / f"runs/bs/push.{seed}.jsonl", "a")
SRC = [(g, json.loads(l)) for g in glob.glob(str(D / "pics.*.jsonl")) for l in open(g) if l.startswith('{"pic": "' + pic)]
g, j = SRC[0]; fam = j["fam"]
with open(g.replace(".jsonl", ".bin"), "rb") as b:
    b.seek(j["off"]); fb = zlib.decompress(b.read(j["len"]))
ends = sorted(set(L.joint()[fam][1]) | set(range(near - 0x180, near + 0x180, 8)))
from fast_plans import first
PLANS = [q for p in glob.glob(str(D / "plans.*.jsonl")) for l in open(p) for q in json.loads(l)["plans"] if "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)))) == fam]
seen, want, allends = {}, collections.Counter(), collections.Counter()
print("sources", len(SRC), "plans", len(PLANS), "kind", fam, flush=True)

def key(snap):
    i, k = E.add(snap)
    if i < 0: return None, None
    if k not in seen:
        seen[k] = {h[2]: h[5:] for h in cells([i], [fb], [e for e in ends if (e > 0x1D4000) == (E.ev.info(i)[0] > 0x1D4000)], 2)}
        if seen[k]: print("  state", k, "hits at", {hex(e): f"{v[0]:08x} {v[1]:08x}" for e, v in seen[k].items()}, flush=True)
    h = cells([i], [fb], [E.ev.info(i)[0]], 1); E.d.fe_drop(i)
    return k, h

def played(st, t2, info):
    m, e = w.m, w.inputs(t2); n["predicted"] += 1
    m.load(st); m.movie(e + [L.R] * 4000); m.dma_log(True); bad, wr, first, ram, cpu, sel, last, since = {}, [], None, None, None, None, m.u32(L.T), m.vi
    while (first is None and m.polls < len(e) + 8) or (first and m.vi < first + 330 and m.vi - since < 45):
        m.frame()
        for x in m.dma_log(True):
            if x[4] and x[7] not in bad: bad[x[7]] = len(bad); first = first or m.vi
            if x[0] and x[7] in bad and 0x32D000 <= x[1] < 0x32E000: wr.append((hex(x[1]), x[3] + 8, x[4], bad[x[7]], m.vi - first))
        if first and ram is None: ram, cpu = m.rdram(0x32D580, 0x30).hex(), [m.u8(0x8032D58C)]
        if first and len(cpu) < 5: cpu.append(m.u8(0x8032D58C))
        if m.s16(sym("gCurrSaveFileNum")) == 4: sel = sel or m.vi
        t = m.u32(L.T)
        if t != last: last, since = t, m.vi
    r = dict(HIT=bool(wr), pic=pic, writes=wr[:6], ram=ram, cpu=cpu, select=sel, first=first, vi=m.vi, alive=m.vi - since < 45, tasks=len(bad), debug=m.u8(0x8032D58C), plan=info, tail=t2)
    n["wrote"] += bool(wr); n["STAGE SELECT"] += bool(sel); n["alive after write"] += bool(wr) and r["alive"]
    log.write(json.dumps(r) + "\n"); log.flush(); print("PLAYED", {k: v for k, v in r.items() if k not in ("plan", "tail")}, flush=True)

def one(j, pl, tr, cam):
    n["variants"] += 1
    x = w.twig(tr, 2221, pl, j["r0"], j["kick"], cam)
    if not x: n["missed"] += 1; return
    tail = x[0]; ln, st, info = len(tail), w.tail_state(tail, len(tail) - 19, w.early), dict(plan=pl, r0=j["r0"], kick=j["kick"], cam=j["cam"])
    good = bad = 0; old = set()
    pats = [[]] + rng.sample([[18], [8], [18, 8], [17], [16], [15]], 2) + [[rng.randint(7, 18) for _ in range(rng.choice((1, 2, 2, 3, 4, 5, 6)))] for _ in range(90)]
    for i, q in enumerate(pats):
        z = tuple(sorted(set(q)))
        if z in old: continue
        old.add(z); t = [int(v, 16) for v in tail]
        for y in q: t[ln - y] |= CD << 16
        t2 = [f"{v:08x}" for v in t]; n["sounds"] += 1
        a = w.sound(st, t2)
        if not a or not a[0] or not a[1]: n["no derail"] += 1; bad += 1
        else:
            allends[a[0]] += 1
            k, h = key(a[1])
            if h: played(st, t2, info)
            if seen.get(k): good += 1; n["state can hit"] += 1; want[hex(a[0])] += 1
            else: bad += 1
        if bad > 2 + 2 * good or not i and not good: break
    n["good variants"] += good > 0

say = 0
while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time(); print(round(say - t0), dict(n), "states", len(seen), "ends in the wanted buffer", sum(v for e, v in allends.items() if (e > 0x1D4000) == (near > 0x1D4000)), "at the wanted end", allends[near], want.most_common(5), flush=True)
    j, pl = SRC[rng.randrange(len(SRC))][1], dict(rng.choice(PLANS)); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    cam, total = {int(k): v for k, v in j["cam"].items()}, len(pl["early"]) + pl["late"]
    head = [e for e in pl["early"] if e <= 2221]
    if rng.random() < .5 and total - len(head) >= 1: head = sorted(rng.sample([x + 1 for x in L.F.jumps(pl["p"]) if x < 2220], rng.randint(0, min(3, total))))
    try: tr = w.trunk(dict(pl, early=head), {q: v for q, v in cam.items() if q <= 2221}, 2221)
    except RuntimeError: continue
    subs = [list(c) for r in range(5) for c in itertools.combinations((2225, 2227, 2229, 2231, 2233), r) if 0 <= total - len(head) - len(c) <= 7]
    for tl in rng.sample(subs, min(7, len(subs))): one(j, dict(pl, early=head + tl, late=total - len(head) - len(tl)), tr, cam)
print("RESULT", dict(n), "states", len(seen), "wanted end", allends[near], want.most_common(10), flush=True)
