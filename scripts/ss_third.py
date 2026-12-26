"""S-11: third-task steering. The ii8 hits write the debug byte, but a later derailed audio task then never ends (RSP loop, ss_why.py). Input of the last few polls cannot change the first derailed task any more, but it changes the lists after it.
So: keep a state hit of ss_steer.py, play its list from POWER-ON to the last polls (same process, state only to repeat the end) and vary only those. SEARCH ONLY (states, no RAM write); ss_watch.py checks from power-on.
    python scripts/ss_third.py <seconds> <seed> <ii8|ii> [hit seeds, comma]   -> runs/ss/hits.<seed>.jsonl, runs/ss/third.<seed>.jsonl"""
import collections, ctypes, glob, hashlib, json, random, sys, time
import n64
from n64 import sym, ROOT, CL, CR, CD, CU, A, B, Z
secs, seed, MODE = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
O = ROOT / "runs/ss"; n64.DLL = ROOT / ("external/n64headless_xr/libn64.dll" if MODE == "ii8" else "external/n64headless_vk/libn64.dll")
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53; HEAD = (PB["input"] + ["00000000"] * 60)[:HN]
F, T, DBG = sym("gCurrSaveFileNum"), sym("gGlobalTimer"), 0x8032D58C; rng = random.Random(seed); m = n64.N64(recompiler=False)
def load(s):
    m.load(s)
    if MODE == "ii8": m.d.n64_rob_reset()
if MODE == "ii8": m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset()
m.movie([int(v, 16) for v in HEAD]); 
while m.polls < HN - 2: m.frame()
S0 = m.save(); print("ready", m.vi, m.polls, flush=True)
H, t0, n, say, res = {}, time.time(), collections.Counter(), 0, collections.defaultdict(collections.Counter)
def refresh():
    for g in glob.glob(str(O / "hits.*.jsonl")):
        for l in open(g):
            if not l.endswith("\n"): continue
            j = json.loads(l)
            if j.get("mode") != MODE or not j.get("HIT") or "tail" not in j or "cpu" not in j or not max(j["cpu"]): continue
            k = hashlib.sha1(json.dumps(j["tail"]).encode()).hexdigest()[:8]; H.setdefault(k, dict(j=j))
def prepare(k):
    h = H[k]; j = h["j"]; e = [int(v, 16) for v in HEAD + j["tail"]]; load(S0); m.movie(e + [0x00100000] * 4000)
    while m.polls < len(e) - 9: m.frame()
    h["e"], h["st"] = e, m.save()
def play(k, x):
    h = H[k]; load(h["st"]); m.movie(x + [0x00100000] * 3000); m.dma_log(True); first, dbg, sel, tasks, wr, odd, last, since = None, 0, None, {}, [], [], m.u32(T), m.vi
    while (first is None and m.polls < len(h["e"]) + 6) or (first and m.vi < first + 330 and m.vi - since < 12):
        m.frame()
        for w, dram, sp, l, cnt, skip, pc, task in m.dma_log(True):
            if cnt and task not in tasks: tasks[task] = len(tasks) + 1; first = first or m.vi; odd.append((m.vi, hex(dram), hex(sp), l + 8, cnt))
            if w and task in tasks and not 0x1C1000 <= dram < 0x201000 and len(wr) < 12: wr.append((hex(dram), l + 8, cnt, tasks[task], m.vi - first))
        if first and not dbg: dbg = m.u8(DBG)
        sel = sel or (m.vi if m.s16(F) == 4 else None); t = m.u32(T)
        if t != last: last, since = t, m.vi
        if first and m.vi > first + 3 and not dbg: break
        if sel and m.vi > sel + 60: break
    return dict(first=first, dbg=dbg, select=sel, alive=m.vi - since < 12, tasks=len(tasks), writes=wr, odd=odd[:4], vi=m.vi)
def change(e):
    x = list(e) + [0x00100000] * 6; ln = len(e)
    for q in range(ln - rng.choice((5, 6, 7, 8)), ln + 2):
        if rng.random() < .55:
            x[q] = (x[q] & 0x0010FFFF) | rng.choice((A, B, Z, CD, CL, CR, CU, A | B, A | CL, B | CR, Z | A, 0, 0)) << 16
            if rng.random() < .4: x[q] = x[q] & 0xFFFF0000 | rng.choice((0, 0x5000, 0xB000, 0x50, 0xB0, 0x3838, 0xC8C8))
    return x
refresh(); out = open(O / f"third.{seed}.jsonl", "a"); done = set(); seen3 = collections.Counter()
while time.time() - t0 < secs:
    if time.time() - say > 60: say = time.time(); refresh(); print(round(say - t0), dict(n), "hits", len(H), "different third writes", len(seen3), flush=True)
    if not H: time.sleep(5); continue
    def val(k): r = res[k]; return (1 + r["alive"] * 5 + r["kinds"]) / (4 + r["n"]) * rng.uniform(.5, 1.5) * (.2 if r["n"] >= 25 and not r["dbg"] else 1)
    k = max(H, key=val)
    if "st" not in H[k]:
        prepare(k); q = play(k, H[k]["e"]); print("hit", k, H[k]["j"]["pic"], H[k]["j"]["st"], "repeats", {a: q[a] for a in ("first", "dbg", "alive", "tasks")}, "poll at derail", m.polls, flush=True); res[k]["n"] += 1
        if not q["dbg"]: res[k]["n"] += 30
        continue
    for _ in range(10):
        x = change(H[k]["e"])
        if (k, str(x)) in done: continue
        done.add((k, str(x))); r = play(k, x); n["tries"] += 1; res[k]["n"] += 1; n["byte"] += bool(r["dbg"]); res[k]["dbg"] += bool(r["dbg"]); key = str([w for w in r["writes"] if w[3] > 1] + r["odd"][1:])
        if r["dbg"] and (k, key) not in seen3: res[k]["kinds"] += 1
        seen3[k, key] += 1
        if not r["dbg"]: continue
        a = bool(r["alive"]); n["alive"] += a; res[k]["alive"] += a; n["SELECT"] += bool(r["select"]); out.write(json.dumps(dict(hit=k, **r, end=[f"{v:08x}" for v in x[len(H[k]["e"]) - 9:]])) + "\n"); out.flush()
        if a:
            print("ALIVE", k, r, flush=True)
            if r["select"]:
                with open(O / f"hits.{seed}.jsonl", "a") as f: f.write(json.dumps(dict(mode=MODE, pic=H[k]["j"]["pic"], end=r["odd"][0][1], st=k, HIT=True, select=r["select"], alive=True, first=r["first"], writes=r["writes"][:8], tail=[f"{v:08x}" for v in x[HN:]], kind="third")) + "\n")
print("RESULT", dict(n), flush=True)
