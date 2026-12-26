"""S-20 step 1, RESEARCH ONLY (state + forced write, L2): which program copies (target, source, length) open the stage select and leave the game alive in cm? After sv_force.py.
Plays an input file from power-on in cm, takes a state 2 VI before the derail. At the task's own write that write is taken back and the bytes a copy would store (from the chip memory at that moment) are stored through the uncached bus.
    python scripts/pc_force.py <movie> <phase> <seconds> <part> <parts> <list name>     -> runs/pc/force.<list>.jsonl (resumable)"""
import collections, ctypes as C, hashlib, json, pathlib, pickle, random, sys, time, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
import n64
import rsp_vk  # noqa: F401
mv, phase, secs, part, parts, name = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; NTH = int(sys.argv[7]) if len(sys.argv) > 7 else 0   # which derailed task gets the write
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"; m = n64.N64(recompiler=False); O = ROOT / "runs/pc"
for k, v in [(3, 32), (4, phase), (5, 5)]: m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
S = n64.sym; T, FILE, AU, DB, LV = S("gGlobalTimer"), S("gCurrSaveFileNum"), S("sAudioEnabled"), S("gDebugLevelSelect"), S("gCurrLevelNum")
R = 0x00100000; full = [int(v, 16) for v in json.load(open(mv))["input"]]
HOOKS = [S(s) for s in ("osRecvMesg", "osSendMesg", "__osDisableInt", "handle_sp_complete", "sequence_channel_process_script", "cur_obj_update", "handle_vblank")]


def bus(a, d):
    for i in range(0, len(d), 4): m.w32(0xA0000000 | a + i, int.from_bytes(d[i:i + 4], "big"))


def first_long(stop):
    while m.vi < stop:
        m.frame()
        for x in m.dma_log(True):
            if x[4] == 255 and not x[0]: return m.vi, x[1], m.polls


tag = hashlib.md5(json.dumps(full[:2400]).encode()).hexdigest()[:8]; f = O / f"fbase.{tag}.{phase}.z"
if f.exists(): m.frame(); first, st = pickle.loads(zlib.decompress(f.read_bytes()))
else:
    m.movie(full + [R] * 9000)
    while m.vi < 4900: m.frame()
    st0 = m.save(); m.dma_log(True); first = first_long(5400); m.load(st0); m.movie(full[:first[2] + 1] + [R] * 9000)
    while m.vi < first[0] - 2: m.frame()
    st = m.save(); g = f.with_suffix(f".{part}"); g.write_bytes(zlib.compress(pickle.dumps((first, st)), 1)); g.replace(f)
e = full[:first[2] + 1] + [R] * 9000; print("derail", first[0], hex(first[1]), first[2], flush=True)


def shape(L): v = L - 1; return (v >> 12) + 1, (v & 0xFF8) + 8


def data(src, L):
    d, im = m.rsp_mem(); b = im if src & 0x1000 else d; r, n = shape(L); a = src & 0xFF8; return bytes(b[(a + i) & 0xFFF] for i in range(r * n))


def play(w):
    """w = (target, source, length halfword), None = as it is, 'back' = own write taken back"""
    m.on_cpu([], None); m.load(st); m.movie(e); m.dma_log(True); q = dict(on=None, w=None, done=None, bad=[]); ram = m.rdram()
    def hook(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            if x[4] == 255 and not x[0] and x[7] not in q["bad"]: q["bad"].append(x[7]); q["on"] = x[7] if len(q["bad"]) == NTH + 1 else q["on"]
            if x[0] and q["on"] == x[7] and not 0x1C1000 <= x[1] < 0x201000 and not q["w"]: q["w"] = (x[1], x[3] + 8, x[4] + 1)
        if q["w"] or q["on"] is not None and (pc & 0xFFFFFFFF) == S("handle_sp_complete"):
            q["done"] = m.vi
            if q["w"] and w:
                a, k, r = q["w"]; bus(a, ram[a:a + k * r]) if a < 0x400000 else None
            if w and w != "back": q["d"] = data(w[1], w[2]); bus(w[0], q["d"])
    m.on_cpu(HOOKS, hook)
    while m.vi < first[0] + 6 + NTH and not q["done"]: m.frame()
    m.on_cpu([], None); sel = None; last, since = m.u32(T), m.vi; lv = []; odd = {}
    while m.vi < 5500 and m.vi - since < 45:
        m.frame(); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None); l = m.s16(LV)
        if not lv or lv[-1][1] != l: lv.append((m.vi, l))
        for x in m.dma_log(True):
            if x[4] and x[7] not in odd: odd[x[7]] = m.vi - first[0]
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 100: break
    d = q.get("d", b""); at = lambda a: d[a - w[0]] if w and w != "back" and w[0] <= a < w[0] + len(d) else None
    return dict(own=q["w"] and (hex(q["w"][0]), *q["w"][1:]), done=q["done"], bytes=[at(a) for a in (0x32D57F, 0x32D587, 0x32D58F)], aud=at(0x32D57C), rst=at(0x32D584), dbg=at(0x32D58C), select=sel, alive=m.vi - since < 45, vi=m.vi, levels=lv[:4], tasks=list(odd.values())[:8], audio=m.u8(AU))


OUT = O / (f"force.{name}.jsonl" if not NTH else f"forceN{NTH}.{name}.jsonl"); had = set()
if OUT.exists():
    for l in open(OUT):
        if l.endswith("\n"): j = json.loads(l); had.add((j["movie"], j["phase"], str(j["w"])))
jobs = [None, "back"] + [tuple(x) for x in json.load(open(O / f"list.{name}.json"))]; jobs = jobs[part::parts]; tally = collections.Counter(); t0 = time.time(); F = open(OUT, "a"); n = 0
for w in jobs:
    k = str(list(w)) if isinstance(w, tuple) else str(w)
    if (mv, phase, k) in had: continue
    if time.time() - t0 > secs: break
    r = play(w); n += 1; tally[("select" if r["select"] else "no select") + (" alive" if r["alive"] else " stops")] += 1
    F.write(json.dumps(dict(movie=mv, phase=phase, w=w, **r)) + "\n"); F.flush()
    if n < 6 or n % 50 == 0: print(round(time.time() - t0), n, w and (w if isinstance(w, str) else [hex(v) for v in w]), r, dict(tally), flush=True)
print("RESULT", mv, phase, name, part, n, round(time.time() - t0), dict(tally), flush=True)
