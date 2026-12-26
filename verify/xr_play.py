"""Skeptic review of S-08, S-09, S-10: play one input list from POWER-ON, fresh process. Own loop; the library sits behind a whitelist (start, frame, input list, reads), so no RAM write, state or hook can be called.
    python verify/xr_play.py <out.json> <list.json with "input"> [set=ii|ri|ir|rr] [exp] [rob knobs=a:1,s:1,j:4000,p:1] [dll=<path>] [watch=5000] [shot=<prefix>]
rr = both recompilers, ii = both interpreters, ri = CPU recompiler + RSP interpreter, ir = CPU interpreter + RSP recompiler. rob = test build with timing knobs (same as vk when all knobs are at rest).
A list that ends before the last fight is continued with R held and watched for <watch> video frames after the first long DMA. Full runs are watched to 400 frames after the credits start."""
import ctypes, hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402

out, src = pathlib.Path(sys.argv[1]), sys.argv[2]
o = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[3:])
mode = o.get("set", "rr")
n64.DLL = ROOT / o.get("dll", "external/n64headless_rob/libn64.dll" if "rob" in o else "external/n64headless_vk/libn64.dll")
rom = ROOT / "roms/baserom.us.z64"
sha = hashlib.sha1(rom.read_bytes()).hexdigest()
assert sha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce", sha
e = [int(v, 16) for v in json.load(open(src))["input"]]
full, n = len(e) > 3000, len(e)
bad = dict(over32=sum(v >> 32 != 0 for v in e), unused_bits=sum(v >> 16 & 0xC0 != 0 for v in e), opposite_dpad=sum((v >> 24 & 3) == 3 or (v >> 26 & 3) == 3 for v in e))
last_input = max(i for i, v in enumerate(e) if v) + 1
m = n64.N64(rom=rom, eeprom="", recompiler=mode != "ii", expansion="exp" in o)
if mode in ("ri", "ir"):
    m.recompiler(mode == "ri", mode == "ir")
for q in filter(None, o.get("knobs", "").split(",")):
    k, v = q.split(":")
    m.d.n64_rob_knob(ctypes.c_int({"j": 0, "p": 1, "s": 2, "a": 3}[k]), ctypes.c_longlong(int(v)))


class Only:
    OK = {"n64_frame", "n64_movie", "n64_polls", "n64_r32", "n64_r16", "n64_r8", "n64_read", "n64_read_rdram", "n64_dma_count", "n64_dma_get", "n64_dma_log", "n64_image"}

    def __init__(self, d):
        self.__dict__.update(_d=d, used=set())

    def __getattr__(self, k):
        if k not in self.OK:
            raise RuntimeError("blocked call " + k)
        self.used.add(k)
        return getattr(self._d, k)


m.d = Only(m.d)
m.movie(e + ([0] * 3000 if full else [0x00100000] * 9000))
S = n64.sym
T, G, LV, AR, CR, SM = map(S, ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry", "gSoundMode"))
SAVE, SEND = 0x207700, 0x207738            # first 0x38 bytes of save file A; flags word at +8
first = star = cred = linput = lvl = None
last, since, stops, levels, flags, tasks, saves, low, on = -1, 0, [], [], [], {}, [], [], False
why, t0, watch, shots = "cap", time.time(), int(o.get("watch", 5000)), {}
low0 = None
while m.vi < 19000:
    if not on and m.polls >= 2200:
        m.dma_log(True)
        on = True
    m.frame()
    if on:
        for w, dram, sp, ln, cnt, skip, pc, task in m.dma_log(True):
            if cnt:
                q = tasks.setdefault(task, dict(vi=m.vi, poll=m.polls, w=w, first=[hex(dram), hex(sp), ln + 8, cnt], long=0, outside=[]))
                q["long"] += 1
                first = first or m.vi
            if w:
                row, step = (ln & 0xFF8) + 8, (ln & 0xFF8) + 8 + skip
                if any(dram + i * step < SEND and dram + i * step + row > SAVE for i in range(cnt + 1)):
                    saves.append((m.vi, m.polls, hex(dram), row, cnt + 1, skip))
                if first and not 0x1C1000 <= dram < 0x201000 and task in tasks and len(tasks[task]["outside"]) < 12:
                    tasks[task]["outside"].append((hex(dram), row, cnt + 1, skip))
    t, k, a, f = m.u32(T), (m.s16(LV), m.s16(AR)), m.u32(G + 12), m.rdram(SAVE, 0x38).hex()
    if t != last:
        if m.vi - since >= 10 and m.vi > 1000:
            stops.append((since, m.vi - since))
        last, since = t, m.vi
    if k != lvl:
        lvl = k
        levels.append((*k, m.vi, m.polls))
        shots[m.vi + 60] = f"{k[0]}_{k[1]}_{m.vi}"
    if m.vi > 1000 and (not flags or flags[-1][2] != f):
        flags.append((m.vi, m.polls, f))
    if a == 0x1909 and star is None:
        star = m.vi
        shots[m.vi + 120] = "grandstar"
    if linput is None and m.polls >= last_input:
        linput = m.vi
    if cred is None and m.u32(CR):
        cred = m.vi
        shots[m.vi + 300] = "credits"
    if "shot" in o and m.vi in shots:
        import rsp_vk
        w, h, px = m.image()
        rgb = bytearray(w * h * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
        rsp_vk.png(f"{o['shot']}_{shots[m.vi]}.png", w, h, bytes(rgb))
    if cred and m.vi > cred + 400:
        why = "credits"
        break
    if first and m.vi - since > watch:
        why = "stands still"
        break
    if full and cred is None and m.polls > n + 900 and m.vi > (first or 5000) + watch:
        why = "list over, no credits"
        break
    if not full and m.vi > (first or 5000) + watch:
        why = "watched"
        break
block = m.rdram(SAVE, 0x38)
res = dict(name=out.stem, src=src, args=sys.argv[3:], dll=str(n64.DLL.relative_to(ROOT)), rom=sha, sound=m.u8(SM), list_sha1=hashlib.sha1(b"".join(v.to_bytes(4, "big") for v in e)).hexdigest()[:12], polls=n, last_input_poll=last_input,
           LAST_INPUT_VI=linput, GRAND_STAR_VI=star, CREDITS_VI=cred, derail=first, flagword=f"{m.u32(0x80207708):08x}", stars=sum(bin(block[12 + i] & 0x7F).count("1") for i in range(25)) + bin(block[8] & 0x7F).count("1"),
           flags=flags[:8], save_dma=saves[:8], grounds=next((x[2] for x in levels if x[0] == 16 and first and x[2] > first or x[0] == 16 and x[2] > 4900), None), alive=m.vi - since < 40, still=m.vi - since, end=why, end_vi=m.vi, end_poll=m.polls,
           longest_after=max([s[1] for s in stops if first and s[0] >= first - 2] + [0]), stops=[s for s in stops if s[0] > 4900][:8], ntasks=len(tasks), tasks=list(tasks.values())[:6], levels=levels, controller_check=bad, calls=sorted(m.d.used), eeprom="blank", seconds=round(time.time() - t0))
out.write_text(json.dumps(res))
