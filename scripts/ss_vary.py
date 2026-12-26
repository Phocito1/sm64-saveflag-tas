"""S-11: steering that starts from a state of the run from POWER-ON of a known hit (same process, vk build, real pictures). No RAM write. Changes only buttons in the last polls (late) or only after the first derailed task got its list (last).
A result here still counts only after ss_check.py in a fresh process: ss_watch.py takes it from runs/ss/hits.<seed>.jsonl.
    python scripts/ss_vary.py <seconds> <seed> <rr|ri|ir|ii|ii8> <chk id,chk id>"""
import sys
import collections, ctypes, json, random, time, pathlib
import n64
from n64 import sym, ROOT, CL, CR, CD, CU, A, B, Z
secs, seed, MODE, ids = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4].split(",")
O = ROOT / "runs/ss"; n64.DLL = ROOT / ("external/n64headless_xr/libn64.dll" if MODE == "ii8" else "external/n64headless_vk/libn64.dll")
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53
F, T, DBG = sym("gCurrSaveFileNum"), sym("gGlobalTimer"), 0x8032D58C; rng = random.Random(seed)
m = n64.N64(recompiler=MODE[:2] != "ii")
if MODE in ("ri", "ir"): m.recompiler(MODE == "ri", MODE == "ir")
if MODE == "ii8": m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2))
base, S0 = {}, None
for k in ids:
    j = json.load(open(O / "chk" / f"{k}.json")); e = [int(v, 16) for v in j["input"]]; ln = len(e)
    if S0 is None:
        m.movie(e + [0x00100000] * 4000)
        while m.polls < HN - 12: m.frame()
        S0 = m.save()
    m.load(S0)
    if MODE == "ii8": m.d.n64_rob_reset()
    m.movie(e + [0x00100000] * 4000)
    while m.polls < ln - 18: m.frame()
    base[k] = (e, m.save(), j["hit"])
print("ready", {k: (len(v[0]), v[1][0]) for k, v in base.items()}, flush=True); t0, n, say = time.time(), collections.Counter(), 0
def change(e, kind):
    e, ln = list(e) + [0x00100000] * 14, len(e); q = ln - 16 + rng.randint(0, 6) if kind == "late" else ln - 6 + rng.randint(0, 4)
    if kind == "late":
        for i in range(ln - 16, ln): e[i] &= ~((CD | CL | CR | CU) << 16)
    end = ln - 7 if kind == "late" else ln + 8
    while q <= end:
        c = rng.choice((CD, CD, CL, CR)) if q < ln - 5 else rng.choice((CD, CD, CL, CR, A, B, Z, A | B)); e[q] |= c << 16
        q += rng.randint(2, 8) if kind == "late" else rng.randint(1, 5)
    return e
best, done = collections.Counter(), set()
while time.time() - t0 < secs:
    if time.time() - say > 60: say = time.time(); print(round(say - t0), dict(n), flush=True)
    k = rng.choice(ids) ; e, st, hit = base[k]; first_try = not n[k]
    kind = "late"; x = list(e) if first_try else change(e, kind); n[k] += 1
    if not first_try and str(x) in done: continue
    done.add(str(x)); m.load(st)
    if MODE == "ii8": m.d.n64_rob_reset()
    m.movie(x + [0x00100000] * 3000); m.dma_log(True); first = None; tasks, wr, odd = {}, [], []; sel = None; last, since = m.u32(T), m.vi; dbg = 0
    while (first is None and m.polls < len(e) + 8) or (first and m.vi < first + 330 and m.vi - since < 60):
        m.frame()
        for w, dram, sp, l, cnt, skip, pc, task in m.dma_log(True):
            if cnt and task not in tasks: tasks[task] = len(tasks) + 1; first = first or m.vi; odd.append((m.vi, hex(dram), hex(sp), l + 8, cnt))
            if w and task in tasks and not 0x1C1000 <= dram < 0x201000: wr.append((hex(dram), l + 8, cnt, tasks[task], m.vi - first))
        dbg = max(dbg, m.u8(DBG) if first else 0); sel = sel or (m.vi if m.s16(F) == 4 else None); t = m.u32(T)
        if t != last: last, since = t, m.vi
        if first and m.vi > first + 6 and not dbg: break
    alive = m.vi - since < 60; n["derail"] += bool(first); n["dbg"] += bool(dbg); n["select"] += bool(sel); n["select, alive"] += bool(sel) and alive
    if first_try: print("same input as from power-on:", k, first, odd[:3], wr[:3], "dbg", dbg, "select", sel, flush=True)
    if dbg: best[k] += 1
    if dbg and not first_try:
        tail = [f"{v:08x}" for v in x[HN:]]
        if sel and alive:
            with open(O / f"hits.{seed}.jsonl", "a") as h: h.write(json.dumps(dict(mode=MODE, pic=hit["pic"], end=odd[0][1], st=k, HIT=True, select=sel, alive=alive, first=first, writes=wr[:8], tail=tail, kind=kind)) + "\n")
        print("PLAYED" if sel and alive else "dbg only", k, kind, odd[:2], wr[:4], "select", sel, "alive", alive, flush=True)
print("RESULT", dict(n), flush=True)
