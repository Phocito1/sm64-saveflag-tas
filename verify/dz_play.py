"""Skeptic review of S-13 and S-14: play one input list from POWER-ON in a fresh process, bare ctypes, any of the research cores.
Only the functions in NEED are ever looked up: start, setting, machine knobs, frame, input list, reads. No memory write, no state, no hook.
    python verify/dz_play.py <name> <list.json> <core> <set rr|ii|ri|ir> [knobs=3:2,4:1] [stop=<vi>] [pics=1]
core = vk, xr, yr, ax, co, cm (external/n64headless_<core>). Knob numbers are those of the core. 3:2 = ii8 in xr and co; cm 3:32,5:5,4:<phase> = model of S-16; ax 3:12 / 3:28 = con12 / con28.
-> runs/dz_review/<name>.json, pictures runs/dz_review/pic/"""
import ctypes as C, hashlib, json, pathlib, re, struct, sys, time, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/dz_review"; (D / "pic").mkdir(parents=True, exist_ok=True)
name, src, core, mode = sys.argv[1:5]
o = dict(a.split("=", 1) for a in sys.argv[5:])
dll = ROOT / f"external/n64headless_{core}/libn64.dll"
rom = ROOT / "roms/baserom.us.z64"; sha = hashlib.sha1(rom.read_bytes()).hexdigest()
assert sha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce", sha
raw = json.load(open(src))["input"]; e = [int(v, 16) for v in raw]
assert all(0 <= v < 2**32 and not v >> 16 & 0xC0 for v in e)
lib = C.CDLL(str(dll))
NEED = dict(n64_init=C.c_int, n64_recompiler=None, n64_frame=None, n64_movie=None, n64_polls=C.c_uint64, n64_r32=C.c_uint32, n64_r16=C.c_uint32, n64_r8=C.c_uint32,
            n64_read_rdram=None, n64_dma_count=C.c_uint32, n64_dma_get=None, n64_dma_log=None, n64_image=C.c_uint32)
if core != "vk": NEED["n64_rob_knob"] = None
f = {}
for k, t in NEED.items(): f[k] = getattr(lib, k); f[k].restype = t
pif = ROOT / "external/ares-src/mia/Firmware/Nintendo 64"
assert f["n64_init"](str(rom).encode(), str(pif).encode(), b"", 0, int(mode != "ii")) == 0
f["n64_recompiler"](int(mode[0] == "r"), int(mode[1] == "r"))
kn = [tuple(map(int, x.split(":"))) for x in filter(None, o.get("knobs", "").split(","))]
for k, v in sorted(kn, key=lambda x: (x[0] != 8, x[0])): f["n64_rob_knob"](C.c_int(k), C.c_longlong(v))
full = e + [0] * 60000
f["n64_movie"]((C.c_uint32 * len(full))(*full), len(full))
SY = {}
for line in open(ROOT / "external/sm64/build/us/sm64.us.map"):
    g = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$", line)
    if g: SY.setdefault(g[2], int(g[1], 16) & 0xFFFFFFFF)
T, G, LV, AR, CR, SM = (SY[x] for x in ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry", "gSoundMode"))
r32 = lambda a: f["n64_r32"](C.c_uint32(a)); r8 = lambda a: f["n64_r8"](C.c_uint32(a)); s16 = lambda a: (f["n64_r16"](C.c_uint32(a)) ^ 0x8000) - 0x8000
IM = (C.c_uint32 * (1280 * 1152))()


def dmas():
    n = f["n64_dma_count"](); b = (C.c_uint32 * (8 * max(n, 1)))(); f["n64_dma_get"](b); f["n64_dma_log"](1)
    return [tuple(b[i * 8:i * 8 + 8]) for i in range(n)]


def shot(tag):
    wh = f["n64_image"](IM, len(IM)); w, h = wh >> 16, wh & 0xFFFF
    if not w: return
    px = bytes(memoryview(IM).cast("B")[:w * h * 4]); rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
    ck = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    (D / "pic" / f"{name}_{tag}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ck(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h)), 6)) + ck(b"IEND", b""))


lastp = max(i for i, v in enumerate(e) if v) + 1
stop, vi, on, want, t0 = int(o.get("stop", 30000)), 0, False, {}, time.time()
r = dict(name=name, src=src, core=core, core_sha1=hashlib.sha1(dll.read_bytes()).hexdigest()[:12], mode=mode, knobs=kn, file_sha1=hashlib.sha1(open(src, "rb").read()).hexdigest(), polls=len(e), last_poll=lastp,
         LAST_INPUT=None, STAR=None, CREDITS=None, LEVEL25=None, SELECT=None, derail=None, list_ends=[], writes=[], flags=[], levels=[])
timer, since, lvl, fl, seen, why = -1, 0, None, None, [], "cap"
while vi < stop:
    if not on and f["n64_polls"]() >= 2200: f["n64_dma_log"](1); on = True
    f["n64_frame"](); vi += 1; polls = f["n64_polls"]()
    for w, dram, sp, ln, cnt, skip, pc, task in (dmas() if on else ()):
        if cnt and not w and task not in seen:
            seen.append(task); r["list_ends"].append([vi, hex(dram), cnt]); r["derail"] = r["derail"] or vi
        if w and task in seen and not 0x1C1000 <= dram < 0x201000 and len(r["writes"]) < 12: r["writes"].append([vi, hex(dram), ln + 8, cnt + 1, skip, seen.index(task) + 1])
    t, k = r32(T), (s16(LV), s16(AR))
    if t != timer: timer, since = t, vi
    if k != lvl:
        lvl = k; r["levels"].append([*k, vi, polls])
        if k[0] == 25 and not r["LEVEL25"]: r["LEVEL25"] = vi; want[vi + 400] = "level25"
    fw = r32(0x80207708)
    if vi > 1000 and fw != fl: fl = fw; r["flags"].append([vi, f"{fw:08x}"])
    if vi > 4900 and not r["SELECT"] and s16(SY["gCurrSaveFileNum"]) == 4: r["SELECT"] = vi
    if r32(G + 12) == 0x1909 and not r["STAR"]: r["STAR"] = vi; want[vi + 120] = "grandstar"
    if not r["LAST_INPUT"] and polls >= lastp: r["LAST_INPUT"] = vi
    if not r["CREDITS"] and r32(CR): r["CREDITS"] = vi; want[vi + 300] = "credits"
    if vi in want: shot(want[vi])
    if vi > 1000 and vi - since > 600: why = "stands still 600"; break
    if r["CREDITS"] and r["STAR"] and vi > r["CREDITS"] + 400: why = "credits"; break
    if r["LEVEL25"] and vi > r["LEVEL25"] + 900: why = "level 25 stays"; break
    if r["LAST_INPUT"] and vi > r["LAST_INPUT"] + 2500: why = "list over"; break
if why != "credits": shot("end")
b = C.create_string_buffer(0x38); f["n64_read_rdram"](C.c_uint32(0x207700), b, 0x38); b = b.raw
r.update(sound=r8(SM), flagword=f"{r32(0x80207708):08x}", stars=sum(bin(b[12 + i] & 0x7F).count("1") for i in range(25)) + bin(b[8] & 0x7F).count("1"), end=why, end_vi=vi, still=vi - since, alive=vi - since < 60, functions=sorted(NEED), seconds=round(time.time() - t0))
r["usable"] = bool(r["derail"] and r["alive"] and int(r["flagword"], 16) & 0xA0)
(D / f"{name}.json").write_text(json.dumps(r))
print(name, r["derail"], r["list_ends"][:1], r["flagword"], "alive" if r["alive"] else "STOPS", r["LAST_INPUT"], r["STAR"], r["CREDITS"], why, r["seconds"], "s", flush=True)
