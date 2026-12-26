"""S-11 (copy of bs_cache.py of S-10): which of the 8 words stops the game when it is written during the FIRST derailed task? RESEARCH ONLY (forced writes, L2). Old text: N-01's cache question at the moments that count. Run v3 from a state before its derail, real pictures, CPU interpreter; 32 junk bytes go to 0x32D588 (uncached store)
while a DERAILED audio task is running (after its first oversized DMA). Is the line dirty then, does the CPU keep the byte, does the stage select open?
    python scripts/bs_cache.py <trials> <seconds>  -> runs/bs/cache.jsonl"""
import collections, json, random, struct, sys, time
from bs_lib import *
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"; O = ROOT / "runs/bs"
HOOKS = [sym(s) for s in ("find_floor_from_list", "alloc_display_list", "mtxf_mul", "note_set_vel_pan_reverb", "cur_obj_update", "geo_process_node_and_siblings", "find_wall_collisions", "sins", "osRecvMesg", "osSendMesg", "sequence_channel_process_script", "vec3f_copy", "__osDisableInt") if s in n64.symbols()]
ACT, AUD, F = sym("gActiveSPTask"), sym("sCurrentAudioSPTask"), sym("gCurrSaveFileNum"); A0 = 0x32D588
e = movie("runs/final/saveflag_run_v3_checked.json"); m = N64(); m.movie(e); m.frame(4975); base = m.save(); m.dma_log(True); first = None; tasks = []
while m.vi < 5045:
    m.frame()
    for x in m.dma_log(True):
        if x[4] and x[7] not in tasks: tasks.append(x[7]); print("derailed task", x[7], "seen at VI", m.vi, flush=True); first = first or m.vi
print("first derail VI", first, "hooks", len(HOOKS), flush=True)
rd = lambda a: struct.unpack(">I", m.rdram(a & 0x7FFFFC, 4))[0]
def dirty(a):
    a &= ~15; return [m.u32(0x80000000 | a + 4 * i) for i in range(4)] != [rd(a + 4 * i) for i in range(4)]
pool = [bytes.fromhex(x) for x in json.load(open(O / "pool.json"))]; rng, t0, c, out = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 8), time.time(), collections.Counter(), open(ROOT / ("runs/ss/poke.%s.jsonl" % sys.argv[3]), "w")
PTR = [None]
def inject(d):
    if TAG == "null": force(m, 0x38F800, d)                                     # same 8 stores to a picture: does the injection itself stop the game?
    elif TAG.startswith("poke"): force(m, A0, d if TAG == "poke" else bytes(4) + d[4:8] + bytes(24), "dma", PTR[0])        # straight into RDRAM, no CPU store: what an SP DMA does
    else: [force(m, A0 + 4 * i, d[4 * i:4 * i + 4]) for i in MASK]
def play(skip, d):
    m.on_cpu([], None); m.load(base); m.movie(e); m.recompiler(cpu=True, rsp=True); m.dma_log(True)
    while m.vi < first - 2: m.frame()
    m.recompiler(cpu=False, rsp=True); q = dict(n=0, on=None, done=None)
    def hook(pc):
        for x in m.dma_log(True):
            if x[4]: q["on"] = x[7]
        if q["on"] is None or m.u32(ACT) != m.u32(AUD) or not m.u32(ACT) or m.rsp_reg(33): return
        q["n"] += 1
        if q["done"] is None and d and q["n"] > skip: q["done"] = (m.vi, dirty(A0)); inject(d)
    m.on_cpu(HOOKS, hook)
    while m.vi < first + 4: m.frame()
    m.on_cpu([], None); m.recompiler(cpu=True, rsp=True); return q
MASKS = dict(all=range(8), dbg=(0, 1), line2=(2, 3, 4, 5), prof=(3,), text=(4,), line3=(6, 7), notext=(0, 1, 2, 3, 5, 6, 7), noprof=(0, 1, 2, 4, 5, 6, 7))
import bisect
names = sorted((v, k) for k, v in n64.symbols().items() if 0x80200000 <= v < 0x80400000); keys = [v for v, _ in names]
def nm(a): i = bisect.bisect_right(keys, a) - 1; return f"{names[i][1]}+{a - names[i][0]:x}" if i >= 0 else hex(a)
MASKS = dict(all=range(8), null=(), poke=(), pokebyte=()); TAG = "all"; PTR[0] = rdram_ptr(m); MASK = (); q = play(10 ** 9, None); N1 = min(q["n"], 173); print("moments", q["n"], "used", N1, flush=True); n = 0; order = list(MASKS)
while time.time() - t0 < float(sys.argv[2]):
    d, k, tag = rng.choice(pool), rng.randrange(N1), order[n % len(order)]; n += 1; TAG = tag; k = rng.randrange(34, 53) if len(sys.argv) > 4 else k; MASK = MASKS[tag]; r = play(k, d)
    if not r["done"] or r["done"][0] > 5011: continue
    m.frame(3); cpu = m.u8(0x8032D58C); sel, t, since = None, m.u32(T), m.vi
    while m.vi < 5270 and m.vi - since < 45:
        m.frame(3); x = m.u32(T)
        if x != t: t, since = x, m.vi
        if m.s16(F) == 4: sel = sel or m.vi
    alive = m.vi - since < 45; th = 0 if alive else m.u32(sym("__osFaultedThread")); tt = th or sym("gGameLoopThread")
    why = None if alive else [hex(th), m.vi, nm(m.u32(tt + 0x11C)), nm(m.u32(tt + 0x104)), hex(m.u32(tt + 0x120)), hex(m.u32(tt + 0x124)), "level", m.s16(LV), "floor", hex(m.u32(G + 0x68))]
    c[tag, "select" if sel else "no", "alive" if alive else "stops"] += 1
    out.write(json.dumps(dict(tag=tag, k=k, at=r["done"][0], dirty=r["done"][1], cpu=cpu, want=d[4], sel=sel, alive=alive, why=why, data=d.hex())) + "\n"); out.flush()
for k, v in sorted(c.items()): print(v, k)