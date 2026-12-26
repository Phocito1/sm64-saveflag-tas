"""S-11: what decides if the game survives the derail in ii8?  SEARCH ONLY (states, no RAM write). Starts from the lists of state hits, plays other C-down/C-left/C-right patterns in the sound window and notes: first list end, first long-DMA end, writes, byte set, alive.
    python scripts/ss_surv.py <seconds> <seed> <pic,pic>     -> runs/ss/surv.<seed>.jsonl"""
import collections, ctypes, glob, json, random, sys, time
import n64
from n64 import sym, ROOT, CL, CR, CD
FAST = "fast" in sys.argv                                    # fast: leave a try as soon as the byte is not set
secs, seed, pics = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(",")
O = ROOT / "runs/ss"; n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53; HEAD = (PB["input"] + ["00000000"] * 60)[:HN]
F, T, DBG = sym("gCurrSaveFileNum"), sym("gGlobalTimer"), 0x8032D58C; rng = random.Random(seed); m = n64.N64(recompiler=False)
def load(s): m.load(s); m.d.n64_rob_reset()
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset(); m.movie([int(v, 16) for v in HEAD])
while m.polls < HN - 2: m.frame()
S0 = m.save(); H = collections.defaultdict(list)
for g in glob.glob(str(O / "hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j.get("mode") == "ii8" and j["pic"] in pics and "tail" in j and "cpu" in j: (any(q.get("plan", {}).get("plan") == j.get("plan", {}).get("plan") for q in H[j["pic"]]) or H[j["pic"]].append(j))
B = {}; print("ready", m.vi, {p: len(v) for p, v in H.items()}, flush=True)
k_ = [0]
def base(p):
    k = rng.randrange(min(40, len(H[p])))
    k_[0] = k
    if (p, k) not in B:
        e = [int(v, 16) for v in HEAD + H[p][k]["tail"]]; load(S0); m.movie(e + [0x00100000] * 4000)
        while m.polls < len(e) - 18: m.frame()
        B[p, k] = e, m.save()
    return B[p, k]
def pattern(e):
    x, ln = list(e), len(e)
    for i in range(ln - 16, ln): x[i] &= ~((CD | CL | CR) << 16)
    q = ln - 16 + rng.randint(0, 6)
    while q <= ln - 7: x[q] |= rng.choice((CD, CD, CL, CR)) << 16; q += rng.randint(2, 8)
    return x
t0, n, say, out = time.time(), collections.Counter(), 0, open(O / f"surv.{seed}.jsonl", "a")
while time.time() - t0 < secs:
    p = rng.choice([q for q in pics if H[q]]); e, st = base(p); x = pattern(e); load(st); m.movie(x + [0x00100000] * 3000); m.dma_log(True); first, dbg, sel, tasks, wr, odd, last, since = None, 0, None, {}, [], [], m.u32(T), m.vi
    while (first is None and m.polls < len(e) + 6) or (first and m.vi < first + (330 if dbg else 45) and m.vi - since < 14):
        m.frame()
        for w, dram, sp, l, cnt, skip, pc, task in m.dma_log(True):
            if cnt and task not in tasks: tasks[task] = len(tasks) + 1; first = first or m.vi; odd.append((m.vi, hex(dram), hex(sp), l + 8, cnt))
            if w and task in tasks and not 0x1C1000 <= dram < 0x201000 and len(wr) < 6: wr.append((hex(dram), l + 8, cnt, tasks[task]))
        if first and not dbg: dbg = m.u8(DBG)
        sel = sel or (m.vi if m.s16(F) == 4 else None); t = m.u32(T)
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 60: break
        if FAST and first and m.vi > first and not dbg: break
    if FAST and first and not dbg: n["no byte"] += 1; continue
    if not first: n["no derail"] += 1; continue
    a = m.vi - since < 14; n["alive" if a else "dead", "byte" if dbg else "no byte"] += 1
    out.write(json.dumps(dict(pic=p, end=odd[0][1], odd=odd[1:], alive=a, dbg=dbg, base=k_[0], sel=sel, writes=wr, rsp=[m.rsp_reg(32)])) + "\n"); out.flush()
    if a and sel:
        print("SELECT, ALIVE", p, odd, wr, sel, flush=True)
        with open(O / f"hits.{seed}.jsonl", "a") as f: f.write(json.dumps(dict(mode="ii8", pic=p, end=odd[0][1], st="surv", HIT=True, select=sel, alive=True, first=first, writes=wr, tail=[f"{v:08x}" for v in x[HN:]], kind="surv")) + "\n")
    if time.time() - say > 40: say = time.time(); print(round(say - t0), {str(a): b for a, b in n.items()}, flush=True)
print("RESULT", {str(a): b for a, b in n.items()}, flush=True)
