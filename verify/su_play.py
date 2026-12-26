"""Skeptic's own player for S-18 and S-19 (prefix su_). ctypes only, no n64.py, cm_play.py or cv_play.py.
    python verify/su_play.py <movie.json> <out.json> <lib> <expansion 0|1> <watch: VI after the last input> <knob:value,...|-> [edit: stereo | cut<N> | idle]
One fresh process = one power-on. Nothing in this file can write memory, load a state or hook the CPU: the only calls that act on the machine are
n64_init, n64_rob_knob (before the first frame), n64_movie (controller) and n64_frame. n64_dma_log only records what the RSP copies.
edit stereo: the hand moves left before the A press at poll 163 instead of after it, so Stereo is chosen; read back as sound_mode 0 (headset is 1). edit cut<N>: the last N polls are 0 (no menu press).
A play is called good only when level 25 is entered, the level script then stands in the loop of levels/ending/script.c, the picture is there, polls and sound go on to the end."""
import ctypes as C, hashlib, json, pathlib, re, struct, sys, zlib
R = pathlib.Path(__file__).resolve().parents[1]
mv, out, lib, exp, watch, knobs = sys.argv[1:7]
edit = sys.argv[7] if len(sys.argv) > 7 else ""
rom = R / "roms/baserom.us.z64"
romsha = hashlib.sha1(rom.read_bytes()).hexdigest()
assert romsha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
e = [int(v, 16) for v in json.load(open(mv))["input"]]
last = max(i for i, v in enumerate(e) if v) + 1
if edit == "stereo":
    for i in range(164, 175):                             # the way back to the file is already done, only y is kept
        e[i] &= 0xFFFF00FF
    for i in range(150, 161):                             # hand moves left BEFORE the A press at 163, so it lands on Stereo
        e[i] = 0x8000
elif edit.startswith("cut"):
    e = e[:last - int(edit[3:])]
dll = R / "external" / lib / "libn64.dll"
d = C.CDLL(str(dll))
d.n64_polls.restype = C.c_uint64
for f in ("n64_r32", "n64_r16", "n64_r8", "n64_image", "n64_dma_count"):
    getattr(d, f).restype = C.c_uint32
assert d.n64_init(str(rom).encode(), str(R / "external/ares-src/mia/Firmware/Nintendo 64").encode(), b"", int(exp), 0) == 0
if knobs != "-":
    for kv in knobs.split(","):
        k, v = kv.split(":")
        d.n64_rob_knob(C.c_int(int(k)), C.c_longlong(int(v)))
d.n64_movie((C.c_uint32 * len(e))(*e), len(e))
r32 = lambda a: d.n64_r32(C.c_uint32(a))
r16 = lambda a: d.n64_r16(C.c_uint32(a))
r8 = lambda a: d.n64_r8(C.c_uint32(a))
sym = {}
for l in (R / "external/sm64/build/us/sm64.us.map").read_text().splitlines():
    m = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*(=.*)?$", l)
    if m:
        sym.setdefault(m[2], int(m[1], 16) & 0xFFFFFFFF)
LV, AR, GT, AF, SM, G = (sym[s] for s in ("gCurrLevelNum", "gCurrAreaIndex", "gGlobalTimer", "gAudioFrameCount", "gSoundMode", "gMarioStates"))
AU, DB, FL = sym["sAudioEnabled"], sym["gDebugLevelSelect"], 0x80207708
WIN = (0x32D570, 0x40)


def ram(a, n):
    b = C.create_string_buffer(n)
    d.n64_read_rdram(C.c_uint32(a), b, n)
    return b.raw


def png(p):
    b = (C.c_uint32 * (1280 * 1152))()
    wh = d.n64_image(b, len(b))
    w, h = wh >> 16, wh & 0xFFFF
    raw = bytes(memoryview(b).cast("B")[:w * h * 4])
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
    ch = lambda t, q: struct.pack(">I", len(q)) + t + q + struct.pack(">I", zlib.crc32(t + q))
    rows = b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    pathlib.Path(p).write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(rows)) + ch(b"IEND", b""))


def dma():
    n = d.n64_dma_count()
    b = (C.c_uint32 * (8 * max(n, 1)))()
    d.n64_dma_get(b)
    d.n64_dma_log(1)
    return [tuple(b[8 * i:8 * i + 8]) for i in range(n)]


ev, vi, old, done, lv25, derail, own, tasks, wr = [], 0, {}, None, None, None, None, {}, []
af = gt = None
sa = sg = 0
pol, pvi, end = 0, 0, None
stop = 5900
before = after = None
prev = ram(*WIN)
while end is None:
    if vi == 4900:
        d.n64_dma_log(1)
    d.n64_frame()
    vi += 1
    now = dict(level=r16(LV), area=r8(AR), dbg=r8(DB), audio=r8(AU), flags=f"{r32(FL):08x}")
    for k, v in now.items():
        if v != old.get(k) and len(ev) < 300:
            ev.append([vi, int(d.n64_polls()), k, v])
    old = now
    if vi > 4900 and (derail is None or vi < derail + 700):
        for x in dma():                                   # (write, dram, sp, length, count, skip, pc, task)
            if x[4] == 255 and x[7] not in tasks:         # a sound list of 256 rows: the task has derailed
                tasks[x[7]] = [vi, hex(x[1])]
                derail = derail or vi
            if x[0] and x[7] in tasks and not 0x1C1000 <= x[1] < 0x201000 and len(wr) < 60:
                wr.append([vi, x[7], hex(x[1]), x[3] + 8, x[4] + 1, hex(x[6])])
        q = ram(*WIN)
        if q[0x18:0x38] != prev[0x18:0x38] and derail and after is None and vi <= derail + 12:
            before, after = prev.hex(), q.hex()
        prev = q
    a, g, p = r32(AF), r32(GT), int(d.n64_polls())
    sa = 0 if a != af else sa + 1
    sg = 0 if g != gt else sg + 1
    af, gt = a, g
    if p != pol:
        pol, pvi = p, vi
    if lv25 is None and now["level"] == 25:
        lv25 = vi
    if done is None and p >= last:
        done = vi
        stop = vi + int(watch)
    if vi > 300 and sa > 200:
        end = "sound thread stands still"
    elif vi > 300 and sg > 200:
        end = "game timer stands still"
    elif p > 200 and vi - pvi > 300:
        end = "no controller poll"
    elif vi >= stop:
        end = "watched to the end"
und = None
if lib.startswith("n64headless_cm"):
    d.n64_cm_words.restype = C.c_uint32
    und = int(d.n64_cm_words(None, 0, 0))
# the script of level 25 (levels/ending/script.c) in segment 0x0E: first word INIT_LEVEL 1b, loop at word 17
seg = r32(0x8033B400 + 4 * 0x0E)
sc = [r32(0x80000000 | (seg + 4 * i) & 0x7FFFFF) for i in range(19)] if seg else []
good = bool(lv25 and end == "watched to the end" and now["level"] == 25)
png(pathlib.Path(out).with_suffix(".png"))
json.dump(dict(movie=mv, edit=edit, input_sha1=hashlib.sha1(" ".join(f"{v:08x}" for v in e).encode()).hexdigest(), polls=len(e), lib=lib, dll=hashlib.sha256(dll.read_bytes()).hexdigest()[:16], rom=romsha, exp=exp, knobs=knobs, last_poll=last,
               good=good, level25=lv25, last_input=done, end=end, watched=vi, final=old, sound_mode=r8(SM), stars=r16(G + 0xAA), derail=derail, tasks=tasks, writes=wr, target_before=before, target_after=after, undefined=und,
               segment14=hex(seg), script14=[f"{v:08x}" for v in sc], timer=r32(GT), events=ev), open(out, "w"))
print(pathlib.Path(out).stem, "GOOD" if good else "no", "derail", derail, "level25", lv25, "last", done, end, vi, "undefined", und, flush=True)
