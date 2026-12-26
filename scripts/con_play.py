"""Play a stored input file from power-on with a chosen sound model. Controller input only: writes, states and hooks are blocked.
    python scripts/con_play.py <movie.json> <log.txt> <rr|ii> <ai knob> [k:v ...]
AI knob, a sum (verify/ax_ares/patch.py): 1 up to date on a read, 2 rounded down to 8 (old ii8), 4 rounded up to 8, 8 console sample period, 16 two beats taken at the start.
Console-measured parts (Accu64): 4 and 8. ii with 12 = "con12", with 28 = "con28". Other knobs: 0 interleave, 1 cartridge delay, 2 SP DMA row clocks."""
import ctypes as C, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
import rsp_vk  # noqa: F401  (sets n64.DLL, so the choice below comes after it)
n64.DLL = ROOT / "external/n64headless_ax/libn64.dll"
rom = ROOT / "roms/baserom.us.z64"
assert hashlib.sha1(rom.read_bytes()).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
mv = json.load(open(sys.argv[1]))
e = [int(v, 16) for v in mv["input"]]
last = max(i for i, v in enumerate(e) if v) + 1
out = open(sys.argv[2], "w")
rec, knob = sys.argv[3] == "rr", int(sys.argv[4])
m = n64.N64(rom=rom, recompiler=rec)
m.d.n64_rob_knob(C.c_int(3), C.c_longlong(knob))
for kv in sys.argv[5:]:
    k, v = map(int, kv.split(":"))
    m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))


def blocked(*a, **k):
    raise RuntimeError("not controller input")


for n in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, n, blocked)
m.movie(e)
S = n64.sym
LV, G, CR, DBG = S("gCurrLevelNum"), S("gMarioStates"), S("gCurrCreditsEntry"), 0x8032D58C
LN, IX, AF = S("gAiBufferLengths"), S("gCurrAiBufferIndex"), S("gAudioFrameCount")


def say(w):
    print(f"vi {m.vi} poll {m.polls} level {m.s16(LV)} act {m.u32(G + 12):08x} flags {m.u32(0x80207708):08x} dbg {m.u8(DBG):02x} {w}", file=out, flush=True)


say(f"start {sys.argv[1]} {' '.join(sys.argv[3:])} last input poll {last}")
old, credit, done, stuck, af = {}, None, 0, 0, None
lens = []
while m.vi < 20000:
    m.frame()
    now = dict(level=m.s16(LV), flags=m.u32(0x80207708), dbg=m.u8(DBG), star=m.u32(G + 12) == 0x1909, credits=m.u32(CR) != 0)
    for k, v in now.items():
        if v != old.get(k):
            say(f"{k} -> {v}")
    old = now
    a = m.u32(AF)
    if a != af:
        lens.append(m.s16(LN + 2 * m.u32(IX)))
        af, stuck = a, 0
    elif m.vi > 300:
        stuck += 1
        if stuck == 120:
            say("SOUND THREAD STOPPED (game frozen or sound dead)")
        if stuck > 600:
            break
    if m.polls >= last and not done:
        done = m.vi
        say("LAST INPUT")
    if now["credits"] and credit is None:
        credit = m.vi
    if credit and m.vi > credit + 400 or done and m.vi > done + 2500:
        break
say("END")
json.dump(lens, open(sys.argv[2].replace(".txt", "_len.json"), "w"))
