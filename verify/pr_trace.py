"""Skeptic check of S-20, own trace. Controller input only from power-on, cm. Every write / state / CPU hook call is blocked.
    python verify/pr_trace.py <movie.json> <phase> <deep 0|1> <stop VI> <out.json>
deep 1: read-only RSP hook with register provenance (which instruction last wrote each register) from two polls before the derail (needs the derail VI, found by a first pass in the same process is not possible -> hook from VI 4995 on)."""
import ctypes as C, hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
import n64
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"
mv, phase, deep, stop, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
hookvi = int(sys.argv[6]) if len(sys.argv) > 6 else 5019
rom = (ROOT / "roms/baserom.us.z64").read_bytes(); assert hashlib.sha1(rom).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
S = n64.sym; m = n64.N64(recompiler=False)
for k, v in ((3, 32), (4, phase), (5, 5)): m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
def blocked(*a, **k): raise RuntimeError("not controller input")
for nme in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu"): setattr(m, nme, blocked)
e = [int(v, 16) for v in json.load(open(mv))["input"]]; m.movie(e)
r = dict(movie=mv, phase=phase, writes=[], changes=[], frames=[]); t0 = time.time()
FL, DBG, LV, FILE, T = 0x80207708, S("gDebugLevelSelect"), S("gCurrLevelNum"), S("gCurrSaveFileNum"), S("gGlobalTimer")
while m.vi < hookvi - 1: m.frame()
r["t_to_hook"] = round(time.time() - t0)
last = {}; n = [0]; st = dict(long=None, wr=None, trail=[], snap=None, wipe=None, cmds=[]); R3 = {1: "rt", 0: "rd"}
def dest(op):
    o = op >> 26
    if o == 0: f = op & 63; return op >> 11 & 31 if f not in (8, 13) else 0
    if o in (3,): return 31
    if o == 1: return 31 if op >> 16 & 0x10 else 0
    if 8 <= o <= 15 or 0x20 <= o <= 0x27: return op >> 16 & 31
    if o == 0x10 and op >> 21 & 31 == 0: return op >> 16 & 31
    if o == 0x12 and op >> 21 & 31 in (0, 2): return op >> 16 & 31
    return 0
def srcs(op):
    o = op >> 26; a, b = op >> 21 & 31, op >> 16 & 31
    if o == 0: f = op & 63; return [b] if f in (0, 2, 3) else [a] if f in (8, 9) else [a, b] if f != 13 else []
    if o in (2, 3, 15): return []
    if o in (4, 5): return [a, b]
    if o in (1, 6, 7) or 8 <= o <= 14: return [a]
    if 0x20 <= o <= 0x27 or o in (0x32, 0x3A): return [a]
    if 0x28 <= o <= 0x2F: return [a, b]
    if o == 0x10: return [b] if a == 4 else []
    return []
def hook(pc, op):
    n[0] += 1; i = n[0]; t = m.d.n64_rsp_tasks()
    if st.get("task") != t and st["wr"] is None: st["task"] = t; last.clear(); st["t0"] = i
    if pc == 0x10C and st["wr"] is None and not st["long"]:
        w = m.rsp_reg(26)
        if w >> 24 == 2 and m.rsp_reg(25) & 0xFFFF > 0x1000: st["wipe"] = (i, hex(w), hex(m.rsp_reg(25)), t)
    if op >> 26 == 0x10 and op >> 21 & 31 == 4:
        rd, v = op >> 11 & 31, m.rsp_reg(op >> 16 & 31)
        if rd == 2 and v >> 12 & 0xFF and not st["long"]: st["long"] = (i, hex(v & 0xFFFFFFFF), t)
        if rd == 3 and st["long"] and st["wr"] is None and t == st["long"][2]:
            st["wr"] = (i, hex(pc), hex(m.rsp_reg(1)), hex(m.rsp_reg(2)), hex(m.rsp_reg(3))); st["dmem"], st["imem"] = m.rsp_mem()
    if st["long"] and t == st["long"][2] and st.get("after", 0) < 60:
        old = [(q, hex(m.rsp_reg(q)), last.get(q)) for q in srcs(op) if q and (last.get(q) or (0,))[0] < (st["wipe"] or st["long"])[0]]
        st["trail"].append((i, hex(pc), f"{op:08x}", old)); st["trail"] = st["trail"][-400:]
        if st["wr"]: st["after"] = st.get("after", 0) + 1
    d = dest(op)
    if d and st["wr"] is None: last[d] = (i, hex(pc), f"{op:08x}")
m.dma_log(True)
while m.vi < stop:
    if m.vi == hookvi and deep and not st["wr"]: m.on_rsp(hook)
    pre = m.rdram(); im0 = m.rsp_mem()[1]; m.frame(); post = None
    log = m.dma_log(True)
    bad = r.setdefault("bad", {})
    for x in log:
        if x[4] == 255 and not x[0]: bad.setdefault(str(x[7]), dict(vi=m.vi, end=hex(x[1]), poll=m.polls))
        if x[0] and str(x[7]) in bad:
            q = [m.vi, x[7], hex(x[1]), hex(x[2]), x[3] + 8, x[4] + 1, x[5]]
            if not (0x1C1000 <= x[1] < 0x201000 and len(r["writes"]) > 40): r["writes"].append(q)
            if x[2] & 0x1000 and x[1] < 0x400000:
                post = post or m.rdram(); N = x[3] + 8; a = x[1]; s = x[2] & 0xFF8
                if x[4] == 0:
                    im = (st.get("imem") or m.rsp_mem()[1]); w = post[a:a + N]
                    r["program_copy"] = dict(vi=m.vi, target=hex(a), src=hex(x[2]), n=N, equals_imem=w == bytes(im[(s + i) & 0xFFF] for i in range(N)), equals_rom=w == rom[0xE7740 + s - 0x80:][:N], equals_ram_text=w == pre[0x32C740 + s - 0x80:][:N],
                                             changed_outside=None)
                    lo = [i for i in range(0, 0x400000, 4) if pre[i:i + 4] != post[i:i + 4]] if deep else []
                    r["program_copy"]["words_changed_in_range"] = sum(a <= i < a + N for i in lo)
                    if deep: pathlib.Path(out + ".mem").write_bytes(pre + post + (st.get("dmem") or b"") + (st.get("imem") or b""))
    if len(r["frames"]) < 3 or m.vi % 50 == 0: r["frames"].append((m.vi, m.polls, f"{m.u32(FL):08x}", m.u8(DBG), m.s16(LV), m.s16(FILE), m.u32(T)))
    if deep and st["wr"] and st.get("after", 0) >= 60: m.on_rsp(None); deep = 0
r.update(flags=f"{m.u32(FL):08x}", cpu_flags=m.read(0x80207700, 0x38).hex(), vi=m.vi, polls=m.polls, dbg=m.u8(DBG), level=m.s16(LV), timer=m.u32(T), sound=m.u8(S("gSoundMode")), secs=round(time.time() - t0))
r["st"] = {k: v for k, v in st.items() if k not in ("dmem", "imem")}
json.dump(r, open(out, "w"), indent=1); print(phase, r.get("bad"), r["writes"][:12], r.get("program_copy"), r["flags"], r["dbg"], r["level"], "vi", r["vi"], "secs", r["secs"], flush=True)
