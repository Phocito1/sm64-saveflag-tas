"""Skeptic check of track COPY section 2. RESEARCH ONLY: state + forced bytes (L2), cm. Own code.
    python verify/pr_force.py <movie.json> <phase> <seconds> <out.jsonl> [last poll of the movie kept: 'derail' = input after the derail replaced by right stick (their setting), 'keep' = the movie's own input]
Cases: all program places p (step 8) grouped by the bytes that land on audio / reset / debug; seeded draw. The program copy's own write is taken back first."""
import collections, ctypes as C, json, pathlib, random, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
import n64
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"
mv, phase, secs, out, how = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]
S = n64.sym; m = n64.N64(recompiler=False)
for k, v in ((3, 32), (4, phase), (5, 5)): m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
inp = [int(v, 16) for v in json.load(open(mv))["input"]]; m.movie(inp + [0] * 4000); m.dma_log(True); keep = collections.deque(maxlen=4); der = None
while m.vi < 5400 and not der:
    if m.vi >= 4940: keep.append(m.save())
    m.frame()
    for x in m.dma_log(True):
        if x[4] == 255 and not x[0] and m.vi > 4900: der = (m.vi, hex(x[1]), m.polls)
print("derail", der, flush=True)
if not der: sys.exit("no derail")
st = keep[0]; e = inp[:der[2] + 1] + [0x00100000] * 6000 if how == "derail" else inp + [0] * 4000
T, FILE, DB, AU, LV = S("gGlobalTimer"), S("gCurrSaveFileNum"), S("gDebugLevelSelect"), S("sAudioEnabled"), S("gCurrLevelNum")
CPU = [S(s) for s in ("handle_sp_complete", "handle_vblank", "osRecvMesg", "osSendMesg", "__osDisableInt")]
def play(case):
    m.on_cpu([], None); m.load(st); m.movie(e); m.dma_log(True); clean = m.rdram(); q = dict(bad=None, own=[], done=None, d=None)
    def cb(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            if x[4] == 255 and not x[0] and q["bad"] is None: q["bad"] = x[7]
            if x[0] and x[7] == q["bad"] and not 0x1C1000 <= x[1] < 0x201000: q["own"].append((x[1], x[3] + 8, x[4] + 1, x[5]))
        if q["own"] or q["bad"] is not None and pc == CPU[0]:
            q["done"] = m.vi
            if case is None: return
            for a, k, r, s in q["own"]:
                for j in range(r):
                    b = a + j * (k + s)
                    if b + k <= 0x400000:
                        for i in range(0, k, 4): m.w32(0xA0000000 | b + i, int.from_bytes(clean[b + i:b + i + 4], "big"))
            if case != "back":
                im = m.rsp_mem()[1]; t, s, N = case; q["d"] = bytes(im[(s + i) & 0xFFF] for i in range(N))
                for i in range(0, N, 4): m.w32(0xA0000000 | t + i, int.from_bytes(q["d"][i:i + 4], "big"))
    m.on_cpu(CPU, cb)
    while m.vi < der[0] + 8 and not q["done"]: m.frame()
    m.on_cpu([], None); sel = None; t0, since = m.u32(T), m.vi; lv = []; p0, since_p = m.polls, m.vi
    while m.vi < 5700 and m.vi - since < 120:
        m.frame(); t = m.u32(T)
        if t != t0: t0, since = t, m.vi
        if m.s16(FILE) == 4 and not sel: sel = m.vi
        if not lv or lv[-1][1] != m.s16(LV): lv.append((m.vi, m.s16(LV)))
        if sel and m.vi >= sel + 200: break
    return dict(own=[(hex(a), *z) for a, *z in q["own"]], done=q["done"], d=q["d"] and q["d"][:40].hex(), select=sel, alive=m.vi - since < 20, vi=m.vi, levels=lv[:5], debug=m.u8(DB), audio=m.u8(AU))
m.load(st); rom = (ROOT / "roms/baserom.us.z64").read_bytes(); im = bytes(0x80) + rom[0xE7740:0xE7740 + 0xE20] + m.rdram(0x32D560, 0x160); at = lambda t, s, a: im[(s + a - t) & 0xFFF]
K = collections.defaultdict(list)
for s in range(0x80, 0xE80, 8):
    t = 0x32D588; K["588 dbg+" if at(t, s, 0x32D58C) else "588 dbg0"].append((t, s, 8))
    t = 0x32D580; K["580 rst0 dbg+" if at(t, s, 0x32D584) == 0 and at(t, s, 0x32D58C) else "580 rst+ dbg+" if at(t, s, 0x32D58C) else "x"].append((t, s, 16))
    t = 0x32D578; z = (at(t, s, 0x32D57C) == 0, at(t, s, 0x32D584) == 0)
    if at(t, s, 0x32D58C): K[f"578 aud{'0' if z[0] else '+'} rst{'0' if z[1] else '+'} dbg+"].append((t, s, 24))
    t = 0x32D568
    if at(t, s, 0x32D58C) and at(t, s, 0x32D584) == 0 and at(t, s, 0x32D57C) == 0: K["568 aud0 rst0 dbg+"].append((t, s, 40))
K.pop("x", None); print({k: len(v) for k, v in K.items()}, flush=True); rng = random.Random(f"pr{phase}{mv}"); [rng.shuffle(v) for v in K.values()]
jobs = [("as is", None), ("back", "back")]; ks = ["588 dbg+", "578 aud0 rst0 dbg+", "578 aud+ rst0 dbg+", "578 aud+ rst+ dbg+", "578 aud0 rst+ dbg+", "580 rst0 dbg+", "580 rst+ dbg+", "588 dbg0", "568 aud0 rst0 dbg+"]
for i in range(8): jobs += [(k, K[k][i]) for k in ks if len(K[k]) > i]
f = open(out, "a"); t0 = time.time(); c = collections.Counter()
for k, w in jobs:
    if time.time() - t0 > secs: break
    r = play(w); c[k, ("select" if r["select"] else "-"), "alive" if r["alive"] else "stops"] += 1
    f.write(json.dumps(dict(movie=mv, phase=phase, how=how, kind=k, w=w, **r)) + "\n"); f.flush(); print(round(time.time() - t0), k, w, r["select"], r["alive"], r["levels"], r["own"], flush=True)
print("RESULT", mv, phase, how, der, {" ".join(k): v for k, v in sorted(c.items())}, flush=True)

