"""S-18, RESEARCH ONLY (forced write, L2). The question: does the DEBUG BYTE ALONE open a stage select that lives, in cm, behind the movement of console_run_3 (long setup), where later derailed tasks end by themselves?
Plays an input file from power-on in cm, state 2 VI before the derail, takes the own junk write back and stores one real 32-byte block. After verify/dz_mute.py.
    python scripts/sv_force.py <movie> <phase> <seconds> <seed>  -> runs/sv/force.jsonl"""
import collections, ctypes as C, json, pathlib, random, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
import n64
import rsp_vk  # noqa: F401
mv, phase, secs, seed = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"; m = n64.N64(recompiler=False)
for k, v in [(3, 32), (4, phase), (5, 5)]: m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
S = n64.sym; T, FILE, AU, DB, LV = S("gGlobalTimer"), S("gCurrSaveFileNum"), S("sAudioEnabled"), S("gDebugLevelSelect"), S("gCurrLevelNum")
R = 0x00100000; full = [int(v, 16) for v in json.load(open(mv))["input"]]
def first_long(at, stop):
    while m.vi < stop:
        m.frame()
        for x in m.dma_log(True):
            if x[4] == 255 and not x[0]: return m.vi, hex(x[1]), m.polls
m.movie(full + [R] * 9000)
while m.vi < 4900: m.frame()
st0 = m.save(); m.dma_log(True); first = first_long(4900, 5300); print("derail", first, flush=True); e = full[:first[2] + 1] + [R] * 9000
m.load(st0); m.movie(e); m.dma_log(True); f2 = first_long(4900, 5300); assert f2 == first, f2
m.load(st0); m.movie(e)
while m.vi < first[0] - 2: m.frame()
st = m.save(); HOOKS = [S(s) for s in ("osRecvMesg", "osSendMesg", "__osDisableInt", "handle_sp_complete", "sequence_channel_process_script", "cur_obj_update", "handle_vblank")]
bus = lambda a, d: [m.w32(0xA0000000 | a + i, int.from_bytes(d[i:i + 4], "big")) for i in range(0, len(d), 4)]
ram = m.rdram()


def play(w, back, until=None):
    m.on_cpu([], None); m.load(st); m.movie(e); m.dma_log(True); q = dict(on=None, w=None, done=None)
    def hook(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            if x[4] and not x[0] and q["on"] is None: q["on"] = x[7]
            if x[0] and q["on"] == x[7] and not 0x1C1000 <= x[1] < 0x201000 and not q["w"]: q["w"] = (x[1], x[3] + 8, x[4] + 1)
        if q["w"] or q["on"] is not None and (pc & 0xFFFFFFFF) == S("handle_sp_complete"):
            q["done"] = m.vi
            if q["w"] and back and q["w"][2] == 1: a, k, _ = q["w"]; bus(a, ram[a:a + k])
            if w: bus(*w)
    m.on_cpu(HOOKS, hook)
    while m.vi < first[0] + 6 and not q["done"]: m.frame()
    m.on_cpu([], None); sel = None; last, since = m.u32(T), m.vi; lv = []; odd = []
    while m.vi < 5700 and m.vi - since < 60:
        m.frame(); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None); l = m.s16(LV)
        if not lv or lv[-1][1] != l: lv.append((m.vi, l))
        for x in m.dma_log(True):
            if x[4] == 255 and not x[0]: odd.append(m.vi - first[0])
        if t != last: last, since = t, m.vi
        if until and m.vi >= until: break
        if sel and m.vi > sel + 300: break
    return dict(own=q["w"] and (hex(q["w"][0]), *q["w"][1:]), select=sel, alive=m.vi - since < 60, vi=m.vi, levels=lv[:5], long=odd[:8], debug=m.u8(DB), audio=m.u8(AU))


pool = [bytes.fromhex(x) for x in json.load(open(ROOT / "runs/bs/pool.json"))]; pool = [d for d in pool if len(d) == 32]; rng = random.Random(f"sv{seed}"); tally = collections.Counter(); t0 = time.time(); n = 0
ok = lambda b: b == 0 or b > 127
KIND = dict(b588=(0x32D588, lambda d: d[4]), b580=(0x32D580, lambda d: ok(d[4]) and d[12] and not d[24]), b578=(0x32D578, lambda d: d[4] and ok(d[12]) and d[20]), b578mute=(0x32D578, lambda d: not d[4] and not d[12] and d[20]), b588text0=(0x32D588, lambda d: d[4] and not d[16]))
F = open(ROOT / "runs/sv/force.jsonl", "a"); names = ["as it is", "taken back"] + list(KIND) * 1000
for kind in names:
    if time.time() - t0 > secs: break
    if kind in KIND:
        a, f = KIND[kind]
        for _ in range(200000):
            d = rng.choice(pool)
            if f(d): break
        else: continue
        w = (a, d)
    else: w = None
    r = play(w, kind != "as it is"); tally[kind, ("select" if r["select"] else "no select") + (" alive" if r["alive"] else " stops")] += 1; n += 1
    F.write(json.dumps(dict(movie=mv, phase=phase, kind=kind, d=w and w[1].hex(), **r)) + "\n"); F.flush()
    if n < 10: print(kind, r, flush=True)
print("RESULT", mv, phase, {" / ".join(k): v for k, v in sorted(tally.items())}, flush=True)
