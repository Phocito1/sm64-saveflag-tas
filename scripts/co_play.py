"""S-14: play one stored run from POWER-ON in the console-variation core (external/n64headless_co) and report glitch / write / survival.
    python scripts/co_play.py <out.json> <run.json> [set=ii8|ii|rr|ri|ir] [knobs=x4:1,x5:339] [end=5250] [full=1] [sizes=1] [trace=<vi>] [dll=...]
Controller input only: no RAM write, no state. Knobs change the emulated machine, never the game memory (exception: x14/x15 change one answer of the audio length register, research only).
Knob numbers: 0 j, 1 p, 2 s, 3 a, 4 exact audio clock, 5 SP DMA extra per 8 bytes (1/256 clock), 6 video phase (clocks), 7 RDP time before the DP interrupt (clocks), 8 seed, 9 PI jitter, 10 SP row jitter,
11 cache miss extra, 12 cache miss jitter, 13 video clock Hz offset, 14 one-shot read number, 15 one-shot change, 17 audio phase (clocks), 18 RDP time jitter. 1 clock = 1/187.5 MHz."""
import ctypes, json, pathlib, sys, time, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402
S = n64.sym
KEYS = 0xA0


def play(run, mode="ii8", knobs=None, end=5250, full=False, sizes=False, trace=0, dll="external/n64headless_co/libn64.dll"):
    n64.DLL = ROOT / dll
    t0 = time.time()
    e = [int(v, 16) for v in json.load(open(ROOT / run))["input"]]
    kn = dict(knobs or {})
    if mode == "ii8":
        kn.setdefault(3, 2)
    m = n64.N64(recompiler=mode in ("rr", "ri", "ir"))
    if mode in ("ri", "ir"):
        m.recompiler(mode == "ri", mode == "ir")
    for k, v in sorted(kn.items(), key=lambda kv: (kv[0] != 8, kv[0])):
        m.d.n64_rob_knob(ctypes.c_int(k), ctypes.c_longlong(int(v)))
    m.movie(e + [0] * 3000 if len(e) > 3000 else e + [0x00100000] * 6000)
    T, G, LV, DBG = S("gGlobalTimer"), S("gMarioStates"), S("gCurrLevelNum"), 0x8032D58C
    li = max(i for i, v in enumerate(e) if v) + 1
    sel = "stagesel" in run
    r = dict(run=pathlib.Path(run).stem, mode=mode, knobs={str(k): v for k, v in (knobs or {}).items()})
    first = star = cred = linput = None
    flags0, last, since, tasks, wr, lv, lvl, sz, odds = None, -1, 0, {}, [], [], None, [], []
    byte_vi = None
    lim = 19000 if full else end
    if sizes:
        m.d.n64_rob_log(1)
    logon = False
    fb, ab = [], []
    while m.vi < lim:
        if not logon and m.polls >= 2200:
            m.dma_log(True); logon = True
        if trace and m.vi == trace:
            m.recompiler(mode in ("rr", "ri"), False)
            m.d.n64_rob_knob(16, ctypes.c_longlong(1))
        m.frame()
        if sizes:
            n = m.d.n64_rob_count()
            buf = (ctypes.c_uint32 * (6 * max(n, 1)))()
            m.d.n64_rob_get(buf); m.d.n64_rob_log(1)
            sz += [(m.vi, *buf[i * 6:i * 6 + 6]) for i in range(n) if buf[i * 6] in ((1, 2, 4, 5, 6) if sizes == "all" else (4, 5))] if sizes != "len" else []
            ab += [buf[i * 6 + 4] for i in range(n) if buf[i * 6] == 4]
        if logon:
            for w, dram, sp, ln, cnt, skip, pc, task in m.dma_log(True):
                if cnt and not w and first is None:
                    first = m.vi
                    r["poll"], r["first"] = m.polls, [hex(dram), hex(sp), ln + 8, cnt]
                if cnt and task not in tasks and len(tasks) < 12:
                    tasks[task] = [m.vi, hex(dram), cnt, w]
                if w and first and not 0x1C1000 <= dram < 0x201000 and len(wr) < 40:
                    wr.append((m.vi, task, hex(dram), ln + 8, cnt + 1, skip))
        t, k = m.u32(T), (m.s16(LV), m.s16(S("gCurrAreaIndex")))
        if t != last:
            last, since = t, m.vi
        if k != lvl:
            lvl = k; lv.append((*k, m.vi, m.polls))
        if m.vi > 4900 and (first is None or m.vi < first + 6):
            fb.append((m.vi, t, m.u16(S("sRenderedFramebuffer")), m.u16(S("sRenderingFramebuffer")), zlib.crc32(m.rdram(0x3B5000 + 160 * 640, 30 * 640))))
        if byte_vi is None and m.vi > 1000 and m.rdram(DBG & 0x7FFFFF, 4)[0]:
            byte_vi = m.vi
        if linput is None and m.polls >= li:
            linput = m.vi
        if m.u32(G + 12) == 0x1909 and star is None:
            star = m.vi
        if cred is None and m.vi > 1000 and m.u32(S("gCurrCreditsEntry")):
            cred = m.vi
        if cred and full and m.vi > cred + 60:
            break
        if first and m.vi - since > 900:
            break
        if full and sel and m.vi > (linput or 1e9) + 400:
            break
    f = m.u32(0x80207708)
    if trace:
        n = m.d.n64_co_count(); buf = (ctypes.c_uint32 * (6 * max(n, 1)))(); m.d.n64_co_get(buf)
        r["odd"] = [tuple(buf[i * 6:i * 6 + 6]) for i in range(n)]
    alive = m.vi - since < 40
    if sel:
        land = byte_vi is not None
        endok = any(x[0] == 25 for x in lv) if "direct" in run else (star is not None if full else any(x[0] == 34 and x[2] > 5000 for x in lv))
    else:
        land = bool(f & KEYS) and first is not None
        endok = cred is not None and star is not None if full else None
    r.update(glitch=first, land=land, flags=f"{f:08x}", byte=byte_vi, alive=alive, stopped=None if alive else since, reached=endok, last_input_vi=linput, star=star, credits=cred, derail_timer=None, tasks=list(tasks.values()), writes=wr, levels=lv, end=m.vi, sec=round(time.time() - t0))
    if sizes:
        r["sizes"] = sz
        r["ab"] = ab
    r["fb"] = fb[-14:]
    return r


if __name__ == "__main__":
    o = dict(a.split("=", 1) for a in sys.argv[3:])
    kn = {int(x.split(":")[0][1:]): int(x.split(":")[1]) for x in filter(None, o.get("knobs", "").split(","))}
    r = play(sys.argv[2], o.get("set", "ii8"), kn, int(o.get("end", 5250)), o.get("full") == "1", o.get("sizes", ""), int(o.get("trace", 0)), o.get("dll", "external/n64headless_co/libn64.dll"))
    pathlib.Path(sys.argv[1]).write_text(json.dumps(r))
    print({k: v for k, v in r.items() if k not in ("odd", "sizes", "writes", "levels")})
