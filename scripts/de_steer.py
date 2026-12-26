"""S-13 copy made by de_mksteer.py, see there. S-11: play the places of ss_live.py with real input and steer the sound until the list end fits. SEARCH ONLY (save states, L2; no RAM write). A hit counts only after ss_check.py from power-on.
    python scripts/ss_steer.py <seconds> <seed> <ii8|ii|rr> [picture,picture]      -> runs/ss/hits.<seed>.jsonl, runs/ss/st.<seed>.jsonl
Copy of the method of sh_steer2.py (S-06): same camera pattern and movement as in the drawing, random speed decays, then random late C buttons."""
import sys
MODE = sys.argv[3]
if MODE != "rr":
    import os; os.environ["SS_SET"] = MODE; import ss_ii8
import collections, glob, json, random, time
import sh_lib as H
from sh_lib import L, D, CD, CL, CR
import ss_scan as SS
from ss_face import plans
from n64 import sym
O, BAND = SS.O, "rr" if MODE == "rr" else "ii8"; OD = O.parent / "de"; (OD / "jstates").mkdir(exist_ok=True)
bs_js = lambda k: next((p for p in (O / "jstates" / f"{k}.z", OD / "jstates" / f"{k}.z") if p.exists()), OD / "jstates" / f"{k}.z")
secs, seed, want = float(sys.argv[1]), int(sys.argv[2]), sys.argv[4].split(",") if len(sys.argv) > 4 else None
rng, w, E, n, say = random.Random(seed), H.World("none"), SS.evaluator(), collections.Counter(), 0
print("world ready", flush=True); t0 = time.time()
ROWS = [json.loads(l) for l in open(D / "pics.31.jsonl")]
ENDS = list(range(0x1D50A8, 0x1D5530, 8)) if BAND == "rr" else list(range(0x1D1E88, 0x1D2310, 8))
F, DBG = sym("gCurrSaveFileNum"), 0x8032D58C
def templates(s):
    """the plans that ss_draw.py <seed s> used (same code)"""
    kinds, used, T = {}, set(), []
    for q in ROWS:
        if q["pic"] != "3596a469": kinds.setdefault((q["plan"]["yaw2"], q["plan"]["v"]), q)
    for y in sorted({k[0] for k in kinds}):
        z = [k for k in sorted(kinds) if k[0] == y]; q = kinds[z[s * 7 % len(z)]]; pl = q["plan"]
        if (pl["yaw2"], round(pl["v"] / 40)) not in used and len(T) < 2: used.add((pl["yaw2"], round(pl["v"] / 40))); T.append(pl)
    return T
def ends():
    """{list end: probability}, {state: probability} of this setting"""
    X, S, N = collections.Counter(), collections.Counter(), 0
    if BAND == "rr":
        from sh_scan import merged; S, X, _ = merged(); return X, S
    for g in glob.glob(str(O / "j8.*.jsonl")) + glob.glob(str(O / "st8.*.jsonl")) + glob.glob(str(OD / "st8.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                for x in json.loads(l)["s"]: X[x[0]] += 1; S[x[1]] += 1; N += 1
    return {k: v / N for k, v in X.items()}, {k: v / N for k, v in S.items()}
PX, PS = ends()
DEAD = collections.Counter()
def places():
    P = {}
    for g in glob.glob(str(OD / "live.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                if j["band"] == BAND and j["good"] and (not want or j["pic"] in want): P.setdefault(j["pic"], j).setdefault("ends", set()).add(int(j["end"], 16))
    runs = collections.defaultdict(collections.Counter)
    for g in glob.glob(str(OD / "st.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                if j["mode"] == MODE: c = runs[j["pic"]]; c["variants"] += 1; c["sounds"] += j["sounds"]; c[j["why"]] += 1; c["hits"] += j["hits"]
    DEAD.clear()                                             # hits per place and how many of them stayed alive
    for g in glob.glob(str(OD / "hits.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                if j.get("mode") == MODE and "cpu" in j: DEAD[j["pic"], 0] += 1; DEAD[j["pic"], 1] += bool(j["alive"])
    return P, runs
def pot(j): return sum(PX.get(e, 0) + .25 * (PX.get(e - 8, 0) + PX.get(e + 8, 0)) + 2e-4 for e in j["ends"])
def value(p, P, runs):
    c = runs[p]
    if want: return pot(P[p])
    if c["picture cannot hit"] >= 8 and not c["can hit"] + c["state cannot hit"]: return 0
    if c["variants"] >= 60 and not c["can hit"]: return 0
    return pot(P[p]) / (1 + 3 * c["sounds"] * pot(P[p]) + c["sounds"] / 2000 + c["hits"]) / (1 + DEAD[p, 0] - DEAD[p, 1]) ** 2
def pattern(tail, rich):
    t, ln = [int(v, 16) for v in tail], len(tail); q = ln - 16 + rng.randint(0, 6)
    while q <= ln - 7: t[q] |= (rng.choice((CD, CD, CL, CR)) if rich else CD) << 16; q += rng.randint(2, 8)
    return [f"{v:08x}" for v in t]
def played(st, t2, info, p, end, k):
    m, e = w.m, w.inputs(t2); m.load(st); m.movie(e + [L.R] * 4000); m.dma_log(True); bad, wr, first, sel, cpu, last, since = {}, [], None, None, [], m.u32(L.T), m.vi
    while (first is None and m.polls < len(e) + 8) or (first and m.vi < first + 330 and m.vi - since < 60):
        m.frame()
        for x in m.dma_log(True):
            if x[4] and x[7] not in bad: bad[x[7]] = len(bad); first = first or m.vi
            if x[0] and x[7] in bad and not 0x1C1000 <= x[1] < 0x201000: wr.append((hex(x[1]), x[3] + 8, x[4], bad[x[7]], m.vi - first))
        if first and len(cpu) < 6: cpu.append(m.u8(DBG))
        if m.s16(F) == 4: sel = sel or m.vi
        t = m.u32(L.T)
        if t != last: last, since = t, m.vi
    dbg = any(int(x[0], 16) <= 0x32D58C < int(x[0], 16) + x[1] * (x[2] + 1) for x in wr)
    r = dict(mode=MODE, pic=p, end=hex(end), st=k, HIT=dbg, select=sel, alive=m.vi - since < 60, first=first, vi=m.vi, cpu=cpu, writes=wr[:8], tasks=len(bad), ram=m.rdram(0x32D560, 0x50).hex(), plan=info, tail=t2)
    n["predicted"] += 1; n["wrote"] += dbg; n["STAGE SELECT"] += bool(sel)
    with open(OD / f"hits.{seed}.jsonl", "a") as h: h.write(json.dumps(r) + "\n")
    print("PLAYED", {a: b for a, b in r.items() if a not in ("plan", "tail")}, flush=True); return dbg
def clean(h): r = h[10:26]; return h[6] in (0x32D570, 0x32D578) and h[7] == 32 and not h[8] and not r[3] >> 24 and not r[5] >> 24 and bool(r[7] >> 24)      # task pointers untouched, reset timer 0
GOOD, FBS, TP, OKPL, KP = {}, {}, {}, collections.defaultdict(list), [q for v in H.pool().values() for q in v]
def family():
    """plans near one that already gave a drawn picture in real play (any process): direction equal, speed within 200"""
    ok = set()
    for g in glob.glob(str(O / "st.*.jsonl")) + glob.glob(str(OD / "st.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                q = json.loads(l)
                if q["mode"] == MODE and q.get("same") and q.get("other"): ok.add((q["other"][1], q["other"][2]))
    return [q for q in KP if any(q["yaw2"] == a and abs(q["v"] - b) < 200 for a, b in ok)]
def variant(j):
    p, s = j["pic"], int(j["file"].split(".")[1]); pl = dict((TP.setdefault(0, plans()) if s >= 1300 else TP.setdefault(s, templates(s)))[j["tpl"]]); other = rng.random() < (.93 if FAM[0] else .6)                             # another speed or second direction often gives the same picture (the angle is rounded) and always other list ends
    if other: pl = dict(rng.choice(OKPL[p]) if OKPL[p] and rng.random() < .3 else rng.choice(FAM[0]) if FAM[0] and rng.random() < .9 else rng.choice(KP))
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}; p0 = dict(pl)
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"]); k = rng.randint(max(0, total - 5), min(total, 4))
    if rng.random() < .8: pl["early"], pl["late"] = sorted(rng.sample([x + 1 for x in js[:-1]], k)), total - k
    r = dict(mode=MODE, pic=p, sounds=0, hits=0, why="missed", early=pl["early"], late=pl["late"]); n["variants"] += 1
    x = w.make(pl, j["r0"], 0, {int(a): b for a, b in j["cam"].items()})
    if not x: return r
    tail, info = x[0], dict(plan=pl, r0=j["r0"], kick=0, cam=j["cam"]); a = w.play(w.plain.save(), tail, cap=1)
    if not a: r["why"] = "no derail"; return r
    r["real"], fb = a["pic"], a["fb"]; r["same"] = a["pic"] == p
    key = L.hashlib.md5(fb[640 * 160:640 * 202]).hexdigest()[:10]; r["key"] = key
    if key not in FBS:
        ids = [E.load((D / "jstates" / f"{q}.z" if BAND == "rr" else bs_js(q)).read_bytes()) for q in dict.fromkeys(j.get("stl", [])[:20] + sorted(PS, key=PS.get, reverse=True)[:12])]
        FBS[key] = {h[2] for h in SS.cells(E, ids, [fb], ENDS, 2)[0] if clean(h)}
        for i in ids: E.d.fe_drop(i)
    if not FBS[key]: r["why"] = "other plan, other picture" if other else "picture cannot hit"; return r
    if other and len(OKPL[p]) < 40: OKPL[p].append(p0)
    r["other"] = other, pl["yaw2"], pl["v"]
    st, S, good, done, i, c0 = w.tail_state(tail, len(tail) - 17), [], 0, set(), 0, time.time(); r["why"] = "state cannot hit"
    near = 0                                                 # a variant has its own set of list ends (about 25): stay only where the right one was seen
    while i < (200 if good and near else 40 if good or near else 8) and time.time() - t0 < secs + 60 and r["hits"] < 3:
        i += 1; t2 = tail if i == 1 else pattern(tail, rng.random() < .5)
        if str(t2) in done: continue
        done.add(str(t2)); a = w.sound(st, t2); r["sounds"] += 1
        if not a or not a[0] or not a[1]: continue
        h, k = E.add(a[1])
        if h < 0: continue
        S.append([a[0], k])
        if (key, k) not in GOOD: GOOD[key, k] = {c[2] for c in SS.cells(E, [h], [fb], ENDS, 2)[0] if clean(c)}
        f = bs_js(k)
        if BAND == "ii8" and not f.exists(): f.write_bytes(E.dump(h))
        E.d.fe_drop(h)
        near += a[0] in FBS[key]
        if GOOD[key, k]: good += 1; r["why"] = "can hit"
        if a[0] in GOOD[key, k]: r["hits"] += played(st, t2, info, p, a[0], k)
    if S:
        with open(OD / (f"st8.{seed}.jsonl" if BAND == "ii8" else f"str.{seed}.jsonl"), "a") as h: h.write(json.dumps(dict(pic=p, s=S, good=[k for k in {q[1] for q in S} if GOOD[key, k]])) + "\n")
    n["sounds"] += r["sounds"]; r["seen"] = near; r["ends"] = [hex(x) for x in sorted(FBS[key])][:8]; return r
FAM = [family()]; print("family", len(FAM[0]), "of", len(KP), flush=True)
while time.time() - t0 < secs:
    if time.time() - say > 90: FAM[0] = family(); say = time.time(); print(round(say - t0), dict(n), flush=True)
    P, runs = places(); v = {p: value(p, P, runs) for p in P}
    if not v or max(v.values()) <= 0: time.sleep(5); continue
    p = max(v, key=lambda p: v[p] * rng.uniform(.3, 1.7)); r = variant(P[p])
    print("  ", p, sorted(map(hex, P[p]["ends"])), "pot %.4f" % pot(P[p]), {a: b for a, b in r.items() if a not in ("mode", "pic")}, flush=True)
    with open(OD / f"st.{seed}.jsonl", "a") as h: h.write(json.dumps(r) + "\n")
print("RESULT", seed, dict(n), flush=True)
