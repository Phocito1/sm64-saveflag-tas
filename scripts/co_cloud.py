"""S-14: the cloud. One power-on play (input only) up to VI 4100 in the documented console C0, then the level load, the restart of the sound and the glitch under many machine variants.
RESEARCH, L2 (own state; memory is never written). Notes the sound phase after the restart, which of the two audio buffers is used, the list end and the result of several stored inputs.
    python scripts/co_cloud.py <process number> <processes> <variants> [out=cloud.jsonl] [mode=small|wide] [ins=rf3,rf4,h605_1,...]
repN = machine N of wide with other noise seeds; from=16 starts at machine 16. mid, big = more noise (cache miss 0..4 / 0..16, DMA row 0..4 / 0..16, PI DMA 0..12 / 0..200 clocks). small = noise only (cache miss 0..1 clock, SP DMA row 0..1): does ONE machine repeat itself?   wide = every timing is also moved inside the range of the sources: which machine is right?"""
import ctypes, json, random, sys, time
import n64
ROOT = n64.ROOT
n64.DLL = ROOT / "external/n64headless_co/libn64.dll"
S = n64.sym
me, procs, nv = map(int, sys.argv[1:4])
o = dict(a.split("=", 1) for a in sys.argv[4:])
LOG = ROOT / "runs/co" / o.get("out", "cloud.jsonl")
mode, R, HEAD = o.get("mode", "small"), 0x00100000, 2243
lib = lambda n: [int(v, 16) for v in json.load(open(ROOT / f"runs/library/saveflag_{n}.json"))["input"]]
rf4 = lib("rf4"); H0 = rf4[:HEAD]


def get(n):
    if n.startswith("rf"):
        e = lib(n); assert e[:HEAD] == H0, n; return e[:2330]
    f, i = n[1:].split("_"); h = json.loads(open(ROOT / f"runs/rf/hits.{f}.jsonl").readlines()[int(i)])
    return H0 + [int(v, 16) if isinstance(v, str) else v for v in h["tail"]]


def variant(i):
    """knob list of variant i (seeded)"""
    if mode == "small": return {4: 1, 5: 339, 8: i, 12: 1, 10: 1}
    if mode == "mid": return {4: 1, 5: 339, 8: i, 12: 4, 10: 4, 9: 12}
    if mode == "big": return {4: 1, 5: 339, 8: i, 12: 16, 10: 16, 9: 200}
    if mode.startswith("rep"): return {**wide(int(mode[3:])), **({8: 1000 + i} if i else {})}   # machine N of wide again, other noise seed
    return wide(i)


def wide(i):
    if i == 0: return {4: 1, 5: 339}
    r = random.Random(f"wide{i}")
    if i == 0: return {4: 1, 5: 339}
    # wide: SP DMA 3.4..4.0 bytes per clock, cache miss 0..12 clocks (of 80), RDP 0..12 ms, PI DMA 0..2000 clocks, crystal +-50 ppm
    return {4: 1, 5: r.randint(270, 420), 8: i, 12: r.randint(0, 4), 11: r.choice([0, 0, 1, 2, 4, 8, 12]), 10: r.randint(0, 4), 7: r.choice([0, 0, r.randint(0, 2250000)]), 1: r.choice([0, r.randint(0, 2000)]), 13: r.randint(-2430, 2430)}


m = n64.N64(recompiler=False)
K = lambda k, v: m.d.n64_rob_knob(ctypes.c_int(k), ctypes.c_longlong(int(v)))
rest = lambda: [K(k, 0) for k in (1, 2, 5, 7, 9, 10, 11, 12, 13, 18)]
names = o.get("ins", "rf3,rf4").split(","); IN = {n: get(n) for n in names}
K(3, 2); K(4, 1); K(5, 339)
m.movie(H0 + [R] * 400)
while m.vi < 4100: m.frame()
base = m.save(); print("base VI", m.vi, "level", m.s16(S("gCurrLevelNum")), flush=True)


def evs():
    n = m.d.n64_rob_count(); b = (ctypes.c_uint32 * (6 * max(n, 1)))(); m.d.n64_rob_get(b); m.d.n64_rob_log(1)
    return [(b[i * 6], b[i * 6 + 1] | b[i * 6 + 2] << 32, b[i * 6 + 3], b[i * 6 + 4]) for i in range(n) if b[i * 6] in (4, 5)]


for i in [x for x in range(nv) if x % procs == me and x >= int(o.get("from", 0))]:
    have = {(r["i"], r["name"]) for r in map(json.loads, LOG.read_text().splitlines()) if r["mode"] == mode} if LOG.exists() else set()
    todo = [n for n in names if (i, n) not in have]
    if not todo: continue
    m.load(base); m.d.n64_rob_reset(); rest(); v = variant(i)
    for k, x in v.items(): K(k, x)
    m.movie(H0 + [R] * 400); m.d.n64_rob_log(1); lvl = None; rd = []; sz = []
    while m.polls < HEAD - 1:
        m.frame()
        for e in evs():
            if e[0] == 5: rd.append((m.vi, e[2] // 4, m.u32(S("gAudioTaskIndex")) & 1))
            else: sz.append(e[3] // 4)
        if lvl is None and m.s16(S("gCurrLevelNum")) == 18: lvl = m.vi
    dry = [j for j, x in enumerate(rd) if x[1] == 0]; last = rd[dry[-1]][0] if dry else None
    ph = [x[1] % 16 for x in rd[(dry[-1] if dry else 0) + 1:][:12]]
    sk = m.save()
    for n in todo:
        m.load(sk); m.d.n64_rob_reset(); m.movie(IN[n] + [R] * 600); m.dma_log(True); m.d.n64_rob_log(1); s2 = list(sz); f = None; lt, since = -1, 0
        while m.vi < 5400 and (f is None or m.vi < f[0] + 90):
            m.frame()
            if f is None: s2 += [e[3] // 4 for e in evs() if e[0] == 4]
            for w, dram, sp, ln, cnt, skip, pc, tk in m.dma_log(True):
                if cnt == 255 and not w and f is None: f = (m.vi, m.polls, hex(dram))
            t = m.u32(S("gGlobalTimer"))
            if t != lt: lt, since = t, m.vi
            if f and m.vi - since > 40: break
        fl = m.u32(0x80207708); alive = m.vi - since < 12
        r = dict(i=i, mode=mode, name=n, knobs=v, level_vi=lvl, dry_vi=last, first_reads=ph, derail=f, flags=f"{fl:08x}", alive=alive, usable=bool(f and alive and fl & 0xA0), sizes=s2[-24:])
        with LOG.open("a") as h: h.write(json.dumps(r) + "\n")
        print(i, n, "lvl", lvl, "dry", last, ph[:8], f, r["flags"], "alive" if alive else "stops", flush=True)

