"""S-13, RESEARCH ONLY (forced write, L2): the rest of the chain in ii8. One S-11 play that normally stops, a real block at 0x32D578 at the honest moment, then the stage select is worked with input only:
the presses of runs/stagesel_direct_1.json, moved so that they start at the first poll with the select on. Does "The End" start and stay? Saves pictures.
    python scripts/de_theend.py <pic.idx> <n blocks>       -> runs/de/theend.<pic>.<n>.png"""
import ctypes
from de_lib import *
import de_sweep as D
tag, N = sys.argv[1], int(sys.argv[2]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); st, e, first = pickle.load(open(O / f"stop8.{tag}.pkl", "rb")); e = e[:-3000]
ref = [int(v, 16) for v in json.load(open(ROOT / "runs/stagesel_direct_1.json"))["input"]]; last = max(i for i, v in enumerate(ref) if v & ~0x00100000); press = ref[2388:last + 1]; print("presses of the known run from poll 2388:", [f"{v:08x}" for v in press], "last", last)
HOOKS = [sym(s) for s in ("osRecvMesg", "osSendMesg", "__osDisableInt", "handle_sp_complete")]; mute = [d for a, d in json.load(open(O / "mute.32.json")) if a == 0x32D578]; rng = random.Random(1360)
for i in range(N):
    m.on_cpu([], None); m.load(st); m.d.n64_rob_reset(); m.movie(e + [0x00100000] * 4000); m.dma_log(True); q = dict(on=False, done=False); d = rng.choice(mute); base = m.rdram(0x32D588, 32)
    def hook(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            q["on"] |= bool(x[4])
            if x[0] and q["on"] and 0x32D000 <= x[1] < 0x32E000: force(m, 0x32D588, base); force(m, 0x32D578, bytes.fromhex(d)); q["done"] = True; return
    m.on_cpu(HOOKS, hook)
    while m.vi < first + 1 and not q["done"]: m.frame()
    m.on_cpu([], None); sel = None
    while m.vi < 5230 and not sel: m.frame(); sel = m.vi if m.s16(FILE) == 4 else None
    if not sel: print(i, "no select", m.vi); continue
    p0 = m.polls; res = None
    for wait in (0, 1, 2, 3):
        S1 = m.save() if wait == 0 else S1
        m.load(S1); m.d.n64_rob_reset(); x = e + [0x00100000] * (p0 + wait - len(e))
        x = x[:p0 + wait] + [v & ~0x00100000 for v in press] + [0] * 4000; m.movie(x); t0 = m.vi; end = None
        while m.vi < t0 + 400 and not end: m.frame(2); end = m.vi if D.where(m) == "ending" else None
        if end:
            m.frame(300); lastin = p0 + wait + len(press); res = (wait, end, "still ending" if ending(m) else "left", "level", m.s16(LV), "timer", m.u32(T), "aud", m.u8(0x8032D57C)); m.frame(60); res += ("timer later", m.u32(T)); break
    print(i, "select", sel, "poll", p0, "THE END" if res else "no ending", res, "stage", m.s16(LV), flush=True)
    if i == 0 and res:
        import zlib; w, h, b = m.image(); rows = b"".join(b"\0" + bytes(v for x in range(w) for v in (b[4 * (y * w + x) + 2], b[4 * (y * w + x) + 1], b[4 * (y * w + x)])) for y in range(h)); ck = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
        (O / f"theend.{tag}.{i}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0)) + ck(b"IDAT", zlib.compress(rows)) + ck(b"IEND", b""))
