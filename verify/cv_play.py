"""Skeptic's own player (S-15 to S-17 review). Talks to the library with ctypes only: no n64.py, cm_play.py or con_play.py.
    python verify/cv_play.py <movie.json> <log.txt> <lib> <recompiler 0|1> <expansion 0|1> <stop vi> <knob:value,...|->
The only calls that can change the machine are n64_init, n64_rob_knob (before the first frame), n64_movie (controller) and n64_frame."""
import ctypes as C, hashlib, json, pathlib, re, sys
R = pathlib.Path(__file__).resolve().parents[1]
mv, log, lib, rec, exp, stop, knobs = sys.argv[1:8]
rom = R / "roms/baserom.us.z64"
assert hashlib.sha1(rom.read_bytes()).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
raw = pathlib.Path(mv).read_bytes()
e = [int(v, 16) for v in json.loads(raw)["input"]]
last = max(i for i, v in enumerate(e) if v) + 1
dll = R / "external" / lib / "libn64.dll"
d = C.CDLL(str(dll))
d.n64_polls.restype = C.c_uint64
for f in ("n64_r32", "n64_r16", "n64_r8", "n64_image"):
    getattr(d, f).restype = C.c_uint32
assert d.n64_init(str(rom).encode(), str(R / "external/ares-src/mia/Firmware/Nintendo 64").encode(), b"", int(exp), int(rec)) == 0
if knobs != "-":
    for kv in knobs.split(","):
        k, v = kv.split(":")
        d.n64_rob_knob(C.c_int(int(k)), C.c_longlong(int(v)))
d.n64_movie((C.c_uint32 * len(e))(*e), len(e))
sym = {}
for l in (R / "external/sm64/build/us/sm64.us.map").read_text().splitlines():
    m = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*(=.*)?$", l)
    if m:
        sym.setdefault(m[2], int(m[1], 16) & 0xFFFFFFFF)
r32 = lambda a: d.n64_r32(C.c_uint32(a))
r16 = lambda a: d.n64_r16(C.c_uint32(a))
r8 = lambda a: d.n64_r8(C.c_uint32(a))
out = open(log, "w")
vi = 0


def say(w):
    print(f"vi {vi} poll {d.n64_polls()} level {r16(sym['gCurrLevelNum'])} act {r32(sym['gMarioStates'] + 12):08x} hp {r16(sym['gMarioStates'] + 0xAE):04x} stars {r16(sym['gMarioStates'] + 0xAA)} flags {r32(0x80207708):08x} {w}", file=out, flush=True)


say(f"start {mv} input sha1 {hashlib.sha1(' '.join(f'{v:08x}' for v in e).encode()).hexdigest()} lib {lib} sha256 {hashlib.sha256(dll.read_bytes()).hexdigest()[:16]} rec {rec} exp {exp} knobs {knobs} last {last}")
old, af, stuck, pol, pvi, done, cred, why = {}, None, 0, 0, 0, None, None, "stop"
while vi < int(stop):
    d.n64_frame()
    vi += 1
    now = dict(level=r16(sym["gCurrLevelNum"]), flags=f"{r32(0x80207708):08x}", menu=r8(0x8032D58C), star=r32(sym["gMarioStates"] + 12) == 0x1909, credits=f"{r32(sym['gCurrCreditsEntry']):08x}")
    for k, v in now.items():
        if v != old.get(k):
            say(f"{k} -> {v}")
    old = now
    a, p = r32(sym["gAudioFrameCount"]), d.n64_polls()
    stuck = 0 if a != af else stuck + 1
    af = a
    if p != pol:
        pol, pvi = p, vi
    if vi > 300 and stuck > 300:
        why = "FREEZE sound thread"
        break
    if p > 200 and vi - pvi > 400:
        why = f"FREEZE no poll since vi {pvi}"
        break
    if done is None and p >= last:
        done = vi
        say("LAST INPUT")
    if cred is None and now["credits"] != "00000000" and vi > 300:
        cred = vi
    if cred and vi >= cred + 120:
        why = "after credits"
        break
    if done and vi > done + 2200:
        why = "2200 vi after last input, no credits"
        break
say(f"sound mode {r8(sym['gSoundMode'])}")
if lib == "n64headless_cv":  # event log of the skeptic's build: AI programming, VI programming, unmapped accesses
    d.n64_cv_events.restype = C.c_uint32
    n = d.n64_cv_events(None)
    b = (C.c_uint32 * (5 * max(n, 1)))()
    d.n64_cv_events(b)
    ev = [(b[5 * i], b[5 * i + 1] | b[5 * i + 2] << 32, b[5 * i + 3], b[5 * i + 4]) for i in range(n)]
    for k, w in ((4, "VI line length write"), (2, "AI_DACRATE"), (3, "AI_BITRATE")):
        say(w + " " + str([(t // 4, a) for q, t, a, _ in ev if q == k][:4]) + " (Count since power-on, value)")
    say("AI_LENGTH stores %d, from idle %d; CPU accesses to unmapped RCP space %d %s" % (sum(q == 1 for q, *_ in ev), sum(q == 1 and x for q, _, _, x in ev), sum(q == 9 for q, *_ in ev), [(hex(a), hex(p)) for q, _, a, p in ev if q == 9][:4]))
say(f"END {why}")
