"""S-11 check from POWER-ON, input only, fresh process, real pictures. The library sits behind a whitelist (start, frame, input list, reads), as in verify/xr_play.py.
    python scripts/ss_check.py <out.json> <list.json with "input"> [set=rr|ri|ir|ii|ii8] [watch=5000] [stereo]
ii8 = both interpreters with audio lengths in steps of 8 (external/n64headless_xr, a=2). stereo = the menu presses that choose the headset are taken out (list from ss_stereo())."""
import ctypes, hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
import n64
out, src = pathlib.Path(sys.argv[1]), sys.argv[2]; o = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[3:]); mode = o.get("set", "rr")
n64.DLL = ROOT / ("external/n64headless_xr/libn64.dll" if mode == "ii8" else "external/n64headless_vk/libn64.dll")
rom = ROOT / "roms/baserom.us.z64"; sha = hashlib.sha1(rom.read_bytes()).hexdigest(); assert sha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
J = json.load(open(src)); e = [int(v, 16) for v in J["input"]]; m = n64.N64(rom=rom, eeprom="", recompiler=mode[:2] != "ii")
if mode in ("ri", "ir"): m.recompiler(mode == "ri", mode == "ir")
if mode == "ii8": m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2))
class Only:
    OK = {"n64_frame", "n64_movie", "n64_polls", "n64_r32", "n64_r16", "n64_r8", "n64_read", "n64_read_rdram", "n64_dma_count", "n64_dma_get", "n64_dma_log", "n64_image"}
    def __init__(self, d): self.__dict__.update(_d=d, used=set())
    def __getattr__(self, k):
        if k not in self.OK: raise RuntimeError("blocked call " + k)
        self.used.add(k); return getattr(self._d, k)
m.d = Only(m.d); full = len(e) > 3000 or "full" in o; last_in = max(i for i, v in enumerate(e) if v) + 1
m.movie(e + ([0] * 4000 if full else [0x00100000] * 9000)); S = n64.sym
T, G, LV, AR, CR, F, SM = map(S, ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry", "gCurrSaveFileNum", "gSoundMode"))
r = dict(name=out.stem, src=src, set=mode, dll=str(n64.DLL.relative_to(ROOT)), polls=len(e), sound=None, derail=None, select=None, star=None, credits=None, last_input_vi=None, writes=[], dbg=[], levels=[], stops=[], flags=[])
last, since, lvl, tasks, on, dbg, fl, t0, watch, act, lo = -1, 0, None, [], False, None, None, time.time(), int(o.get("watch", 5000)), None, None
while m.vi < 24000:
    if not on and m.polls >= 2200: m.dma_log(True); on = True
    m.frame()
    if on:
        for w, dram, sp, ln, cnt, skip, pc, task in m.dma_log(True):
            if cnt and task not in tasks: tasks.append(task); r["derail"] = r["derail"] or m.vi; r.setdefault("odd", []).append([m.vi, hex(dram), hex(sp), ln + 8, cnt])
            if w and task in tasks and not 0x1C1000 <= dram < 0x201000 and len(r["writes"]) < 40: r["writes"].append([m.vi, hex(dram), ln + 8, cnt, skip, tasks.index(task) + 1])
    t, k, d, a = m.u32(T), (m.s16(LV), m.s16(AR)), m.u8(0x8032D58C), m.u32(G + 12)
    if t != last:
        if m.vi - since >= 10 and m.vi > 1000: r["stops"].append((since, m.vi - since))
        last, since = t, m.vi
    if k != lvl: lvl = k; r["levels"].append((*k, m.vi, m.polls))
    if m.vi > 1000 and d != dbg: dbg = d; r["dbg"].append((m.vi, m.polls, d))
    f = m.u32(0x80207708)
    if m.vi > 1000 and f != fl: fl = f; r["flags"].append((m.vi, f"{f:08x}"))
    if m.vi > 1000 and m.s16(F) == 4 and not r["select"]: r["select"] = m.vi; r["select_poll"] = m.polls
    if a == 0x1909 and act != a and not r["star"]: r["star"] = m.vi
    act = a
    if r["last_input_vi"] is None and m.polls >= last_in: r["last_input_vi"] = m.vi
    if m.u32(CR) and not r["credits"]: r["credits"] = m.vi
    if m.vi - since > watch: r["end"] = "stands still"; break
    if not full and m.vi > (r["derail"] or 5000) + watch or full and m.polls > len(e) + 1500: r["end"] = "watched"; break
r.update(sound=m.u8(SM), still=m.vi - since, alive=m.vi - since < 60, end_vi=m.vi, seconds=round(time.time() - t0), calls=sorted(m.d.used), tasks=len(tasks), list_sha1=hashlib.sha1(b"".join(v.to_bytes(4, "big") for v in e)).hexdigest()[:12]); out.write_text(json.dumps(r))
print({k: v for k, v in r.items() if k not in ("calls", "stops")}, "longest stop after derail", max([s[1] for s in r["stops"] if r["derail"] and s[0] > r["derail"] - 3] + [0]))
