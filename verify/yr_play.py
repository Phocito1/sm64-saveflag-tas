"""Skeptic review of S-11 and S-12: play one input list from POWER-ON in a fresh process. Own loop on bare ctypes, does not use scripts/n64.py.
Only the functions in NEED are ever looked up in the library: start, setting, frame, input list, reads. No memory write, no state, no hook.
    python verify/yr_play.py <name> <list.json> <rr|ri|ir|ii|ii8> [core=vk|xr|yr] [knobs=p:1,s:1,a:2] [exp] [until25] [watch=5000] [ailog=<vi>]
rr = CPU+RSP recompiler, ri = CPU recompiler + RSP interpreter, ir = the opposite, ii = both interpreters, ii8 = ii and AI length knob a=2 of the research core.
-> runs/yr_review/<name>.json, pictures runs/yr_review/pic/<name>_*.png"""
import ctypes as C, hashlib, json, pathlib, re, struct, sys, time, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
name, src, mode = sys.argv[1:4]
o = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[4:])
D = ROOT / "runs/yr_review"
core = o.get("core", "xr" if mode == "ii8" or "knobs" in o else "vk")
dll = ROOT / f"external/n64headless_{core}/libn64.dll"
rom = ROOT / "roms/baserom.us.z64"
sha = hashlib.sha1(rom.read_bytes()).hexdigest()
assert sha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce", sha
raw = json.load(open(src))["input"]
e = [int(v, 16) for v in raw]
assert all(0 <= v < 2**32 and not v >> 16 & 0xC0 for v in e)
lib = C.CDLL(str(dll))
NEED = dict(n64_init=C.c_int, n64_recompiler=None, n64_frame=None, n64_movie=None, n64_polls=C.c_uint64, n64_r32=C.c_uint32, n64_r16=C.c_uint32, n64_r8=C.c_uint32,
            n64_read_rdram=None, n64_dma_count=C.c_uint32, n64_dma_get=None, n64_dma_log=None, n64_image=C.c_uint32)
if core != "vk":
    NEED.update(n64_rob_knob=None, n64_rob_log=None, n64_rob_count=C.c_uint32, n64_rob_get=None)
f = {}
for k, t in NEED.items():
    f[k] = getattr(lib, k); f[k].restype = t
pif = ROOT / "external/ares-src/mia/Firmware/Nintendo 64"
assert f["n64_init"](str(rom).encode(), str(pif).encode(), b"", int("exp" in o), int(mode[:2] != "ii")) == 0
cpu, rsp = mode[0] == "r", mode[1] == "r"
f["n64_recompiler"](int(cpu), int(rsp))
kn = ([("a", 2)] if mode == "ii8" else []) + [(x.split(":")[0], int(x.split(":")[1])) for x in filter(None, o.get("knobs", "").split(","))]
for k, v in kn:
    f["n64_rob_knob"](C.c_int("jpsa".index(k)), C.c_longlong(v))
full = e + [0] * 60000
f["n64_movie"]((C.c_uint32 * len(full))(*full), len(full))
SY = {}
for line in open(ROOT / "external/sm64/build/us/sm64.us.map"):
    g = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$", line)
    if g: SY.setdefault(g[2], int(g[1], 16) & 0xFFFFFFFF)
T, G, LV, AR, CR, SM, DB, FN, RN = (SY[x] for x in ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry", "gSoundMode", "gDebugLevelSelect", "gCurrSaveFileNum", "gMarioStates"))
assert DB == 0x8032D58C
r32 = lambda a: f["n64_r32"](C.c_uint32(a)); r16 = lambda a: f["n64_r16"](C.c_uint32(a)); r8 = lambda a: f["n64_r8"](C.c_uint32(a)); s16 = lambda a: (r16(a) ^ 0x8000) - 0x8000
IM = (C.c_uint32 * (1280 * 1152))()


def ram(a, n):
    b = C.create_string_buffer(n); f["n64_read_rdram"](C.c_uint32(a), b, n); return b.raw


def dmas():
    n = f["n64_dma_count"](); b = (C.c_uint32 * (8 * max(n, 1)))(); f["n64_dma_get"](b); f["n64_dma_log"](1)
    return [tuple(b[i * 8:i * 8 + 8]) for i in range(n)]


def shot(tag):
    wh = f["n64_image"](IM, len(IM)); w, h = wh >> 16, wh & 0xFFFF
    if not w: return None
    px = bytes(memoryview(IM).cast("B")[:w * h * 4]); rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
    ck = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    (D / "pic" / f"{name}_{tag}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ck(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h)), 6)) + ck(b"IEND", b""))
    pics[tag] = hashlib.sha1(bytes(rgb)).hexdigest()[:10]


last_poll = max(i for i, v in enumerate(e) if v) + 1
watch, vi, on, pics, want, t0 = int(o.get("watch", 5000)), 0, False, {}, {}, time.time()
r = dict(name=name, src=src, setting=mode, core=str(dll.relative_to(ROOT)), core_sha1=hashlib.sha1(dll.read_bytes()).hexdigest()[:12], knobs=kn, rom=sha, eeprom="blank", expansion="exp" in o, list_sha1=hashlib.sha1("".join(raw).encode()).hexdigest()[:12],
         file_sha1=hashlib.sha1(open(src, "rb").read()).hexdigest(), polls=len(e), last_input_poll=last_poll, LAST_INPUT_VI=None, GRAND_STAR_VI=None, CREDITS_VI=None, derail=None, derail_poll=None, select_vi=None, level25_vi=None, dbg=[], flags=[], levels=[], stops=[], tasks=[], writes=[], save_writes=[])
timer, since, lvl, act, fl, dbg, seen, dig, ai, why, live = -1, 0, None, None, None, None, [], hashlib.sha1(), [], "cap", None
if "ailog" in o: f["n64_rob_log"](1)
while vi < 60000:
    if not on and f["n64_polls"]() >= 2200: f["n64_dma_log"](1); on = True
    f["n64_frame"](); vi += 1; polls = f["n64_polls"]()
    if on:
        for w, dram, sp, ln, cnt, skip, pc, task in dmas():
            if cnt and not w and task not in seen:       # a multi-row READ into DMEM = derailed task
                seen.append(task); r["tasks"].append([vi, hex(dram), hex(sp), ln + 8, cnt])
                if r["derail"] is None: r["derail"], r["derail_poll"] = vi, polls
            if w and task in seen and not 0x1C1000 <= dram < 0x201000 and len(r["writes"]) < 12: r["writes"].append([vi, hex(dram), ln + 8, cnt + 1, skip, seen.index(task) + 1])
            if w and r["derail"] and len(r["save_writes"]) < 6 and any(dram + i * (ln + 8 + skip) < 0x207738 and dram + i * (ln + 8 + skip) + ln + 8 > 0x207700 for i in range(cnt + 1)): r["save_writes"].append([vi, hex(dram), ln + 8, cnt + 1, skip])
    if "ailog" in o:
        n = f["n64_rob_count"](); b = (C.c_uint32 * (6 * max(n, 1)))(); f["n64_rob_get"](b); f["n64_rob_log"](1)
        ai += [(b[i * 6 + 3], b[i * 6 + 4]) for i in range(n) if b[i * 6] == 5]
        if vi >= int(o["ailog"]): why = "ailog"; break
    t, k, a, d = r32(T), (s16(LV), s16(AR)), r32(G + 12), r8(DB)
    dig.update(struct.pack(">IIhhIIIIHB", t, polls & 0xFFFFFFFF, *k, a, r32(G + 0x3C), r32(G + 0x40), r32(G + 0x44), r16(RN + 0xAC), d))
    if t != timer:
        if vi - since >= 10 and vi > 1000: r["stops"].append([since, vi - since])
        timer, since = t, vi
    if k != lvl:
        lvl = k; r["levels"].append([*k, vi, polls])
        if vi > 4900: want[vi + 60] = f"lvl{k[0]}_{vi}"
        if k[0] == 25 and not r["level25_vi"]: r["level25_vi"] = vi; want[vi + 400] = "level25_plus400"
    fw = ram(0x207700, 0x38).hex()
    if vi > 1000 and fw != fl: fl = fw; r["flags"].append([vi, polls, fw]) if len(r["flags"]) < 10 else None
    if vi > 1000 and d != dbg: dbg = d; r["dbg"].append([vi, polls, d])
    if vi > 4900 and s16(FN) == 4 and not r["select_vi"]: r["select_vi"] = vi
    if lvl[0] == 26 and vi > 4900 and "select" not in pics and vi not in want: want[vi + 1] = "select"; pics["select"] = "pending"
    if a == 0x1909 and act != a and not r["GRAND_STAR_VI"]: r["GRAND_STAR_VI"] = vi; want[vi + 120] = "grandstar"
    act = a
    if r["LAST_INPUT_VI"] is None and polls >= last_poll: r["LAST_INPUT_VI"] = vi
    if r["CREDITS_VI"] is None and r32(CR): r["CREDITS_VI"] = vi; want[vi + 300] = "credits"
    if vi in want: shot(want[vi])
    if vi - since > watch and vi > 1000: why = "stands still"; break
    if "until25" in o:
        if r["level25_vi"] and vi > r["level25_vi"] + 900: why = "level 25 shown"; break
        continue
    if r["CREDITS_VI"] and r["GRAND_STAR_VI"] and vi > r["CREDITS_VI"] + 400: why = "credits"; break
    if (r["CREDITS_VI"] is None or r["GRAND_STAR_VI"] is None) and r["LAST_INPUT_VI"] and vi > r["LAST_INPUT_VI"] + watch: why = "watched"; break
shot("end")
b = bytes.fromhex(fl or "00" * 56)
r.update(sound=r8(SM), flagword=f"{r32(0x80207708):08x}", stars=sum(bin(b[12 + i] & 0x7F).count("1") for i in range(25)) + bin(b[8] & 0x7F).count("1"), end=why, end_vi=vi, end_poll=f["n64_polls"](), still=vi - since, alive=vi - since < 60, longest_after=max([s[1] for s in r["stops"] if r["derail"] and s[0] >= r["derail"] - 2] + [0]),
         pics=pics, digest=dig.hexdigest()[:16], functions=sorted(NEED), seconds=round(time.time() - t0))
if ai:
    v = [x[0] for x in ai]; r["ai"] = dict(reads=len(v), not_mult8=sum(x % 8 != 0 for x in v), zero=sum(x == 0 for x in v), zero_while_busy=sum(x[0] == 0 and x[1] > 0 for x in ai), first=v[:int(o.get("keep", 40))])
(D / f"{name}.json").write_text(json.dumps(r))
