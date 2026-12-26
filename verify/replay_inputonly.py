"""Read-only replay of a full input file from power-on with real pictures. Every call that could change the machine other than the
controller input is replaced by one that raises, so a finished run used input only.

    python verify/replay_inputonly.py <movie.json> <log.txt> <picture prefix or -> [fresh hex sha1 of the ROM is checked]
"""
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402

n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
from rsp_vk import png  # noqa: E402

rom = ROOT / "roms/baserom.us.z64"
sha = hashlib.sha1(rom.read_bytes()).hexdigest()
assert sha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce", sha
src, out, pre = sys.argv[1], open(sys.argv[2], "w"), sys.argv[3]
e = [int(v, 16) for v in json.load(open(src))["input"]]
last_input = max(i for i, v in enumerate(e) if v) + 1
m = n64.N64(rom=rom)


def blocked(*a, **k):
    raise RuntimeError("something other than controller input was attempted")


for name in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, name, blocked)
m.movie(e)
S = n64.sym
LV, AR, T, G, CR = S("gCurrLevelNum"), S("gCurrAreaIndex"), S("gGlobalTimer"), S("gMarioStates"), S("gCurrCreditsEntry")


def say(what):
    print(f"vi {m.vi} poll {m.polls} timer {m.u32(T)} level {m.s16(LV)}.{m.s16(AR)} act {m.u32(G + 12):08x} "
          f"flags {m.u32(0x80207708):08x} {what}", file=out, flush=True)


def shot(tag):
    if pre == "-":
        return
    w, h, px = m.image()
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
    png(f"{pre}_{tag}.png", w, h, bytes(rgb))


say(f"start {src} polls {len(e)} last input {last_input} sound mode {m.u8(S('gSoundMode'))}")
where = act = flags = None
timer, since, credit, done = -1, 0, None, False
pics = {}
while m.vi < 24000:
    m.frame()
    t = m.u32(T)
    if t != timer:
        if m.vi - since > 60 and since:
            say(f"STALL of {m.vi - since} video frames ended")
        timer, since = t, m.vi
    k, a, f = (m.s16(LV), m.s16(AR)), m.u32(G + 12), m.u32(0x80207708)
    if k != where:
        where = k
        say("level")
        pics[m.vi + 60] = f"level{k[0]}_{k[1]}_{m.vi}"
    if f != flags:
        flags = f
        say("save flags changed")
    if a != act and a == 0x1909:
        say("GRAND STAR")
        pics[m.vi + 120] = "grandstar"
    act = a
    if m.polls >= last_input and not done:
        done = True
        say("LAST INPUT")
    if m.u32(CR) and credit is None:
        credit = m.vi
        say("CREDITS")
        pics[m.vi + 300] = "credits"
    if m.vi in pics:
        shot(pics[m.vi])
    if credit and m.vi > credit + 400 or m.polls > len(e) + 900 and credit is None or m.vi - since > 7000:
        break
say(f"END credits {credit} sound mode {m.u8(S('gSoundMode'))} still for {m.vi - since}")
