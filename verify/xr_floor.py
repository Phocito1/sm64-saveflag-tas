"""Skeptic review of S-10: why does N-01's state die with junk over the debug bytes and the derailed runs not? Read-only play from POWER-ON (whitelist of xr_play.py's kind): Mario's floor pointer, speed, action and place, per controller poll.
debug_print_speed_action_normal (mario.c:1232-1251) reads m->floor->normal without a NULL check, but only when gShowDebugText (0x8032D598) is not zero.
    python verify/xr_floor.py <out.txt> <list.json or movie> <first poll> <last poll>"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
if sys.argv[2] == "movie":
    import m64lib
    e = m64lib.headset()
else:
    e = [int(v, 16) for v in json.load(open(sys.argv[2]))["input"]]
m = n64.N64()


def blocked(*a, **k):
    raise RuntimeError("only controller input is allowed")


for q in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, q, blocked)
m.movie(e + [0x00100000] * 3000)
G, T, LV = n64.sym("gMarioStates"), n64.sym("gGlobalTimer"), n64.sym("gCurrLevelNum")
out, seen = open(sys.argv[1], "w"), -1
a, b = int(sys.argv[3]), int(sys.argv[4])
while m.polls <= b:
    m.frame()
    if m.polls != seen and m.polls >= a:
        print("poll", m.polls, "vi", m.vi, "timer", m.u32(T), "level", m.s16(LV), "floor", hex(m.u32(G + 0x68)), "act", hex(m.u32(G + 12)), "v", round(m.f32(G + 0x54)), "pos", [round(m.f32(G + 0x3C + 4 * i)) for i in range(3)], file=out, flush=True)
    seen = m.polls
