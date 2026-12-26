"""S-10, RESEARCH ONLY (forced writes, L2): N-01's cache question at the moments that count. Run v3 from a state before its derail, real pictures, CPU interpreter; 32 junk bytes go to 0x32D588 (uncached store)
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
pool = [bytes.fromhex(x) for x in json.load(open(O / "pool.json"))]; rng, t0, c, out = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 8), time.time(), collections.Counter(), open(O / ("cache.jsonl" if len(sys.argv) < 4 else "cache." + sys.argv[3] + ".jsonl"), "w")
def play(skip, d):
    m.on_cpu([], None); m.load(base); m.movie(e); m.recompiler(cpu=True, rsp=True); m.dma_log(True)
    while m.vi < first - 2: m.frame()
    m.recompiler(cpu=False, rsp=True); q = dict(n=0, on=None, done=None)
    def hook(pc):
        for x in m.dma_log(True):
            if x[4]: q["on"] = x[7]
        if q["on"] is None or m.u32(ACT) != m.u32(AUD) or not m.u32(ACT) or m.rsp_reg(33): return
        q["n"] += 1
        if q["done"] is None and d and q["n"] > skip: q["done"] = (m.vi, dirty(A0)); force(m, A0, d)
    m.on_cpu(HOOKS, hook)
    while m.vi < first + 4: m.frame()
    m.on_cpu([], None); m.recompiler(cpu=True, rsp=True); return q
q = play(10 ** 9, None); print("hook moments inside derailed tasks", q["n"], "obs", m.vi, obs(m), flush=True)
while m.vi < 5270: m.frame()
print("control without junk, VI", m.vi, obs(m), "file", m.s16(F), "timer", m.u32(T), flush=True)
for i in range(int(sys.argv[1])):
    if time.time() - t0 > float(sys.argv[2]) or not q["n"]: break
    d, k = rng.choice(pool), rng.randrange(q["n"]); r = play(k, d)
    if not r["done"]: c["not injected"] += 1; continue
    m.frame(3); cpu, ram = m.u8(0x8032D58C), m.rdram(A0, 32)[4]; sel, t, since = None, m.u32(T), m.vi
    while m.vi < 5270 and m.vi - since < 45:
        m.frame(3); x = m.u32(T)
        if x != t: t, since = x, m.vi
        if m.s16(F) == 4: sel = sel or m.vi
    c["dirty" if r["done"][1] else "not dirty", "CPU keeps byte" if cpu == d[4] else "byte lost", "select" if sel else "no select", "alive" if m.vi - since < 45 else "stops"] += 1
    out.write(json.dumps(dict(k=k, at=r["done"][0], dirty=r["done"][1], cpu=cpu, want=d[4], ram=ram, sel=sel, alive=m.vi - since < 45, data=d.hex())) + "\n"); out.flush()
for k, v in c.most_common(): print(v, k)
print("seconds", round(time.time() - t0))

