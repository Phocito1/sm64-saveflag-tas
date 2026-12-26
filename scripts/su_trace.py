"""S-05: per-poll trace of a movie from power-on, input only, no states, no writes.
    python scripts/su_trace.py <movie.json | base | plain> <first poll> <last poll> <out.txt> [vk]"""
import sys
import n64
if "vk" in sys.argv:
    import rsp_vk  # noqa: F401
import m64lib
from n64 import N64, sym
from tas import Tas

src, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), open(sys.argv[4], "w")
e = {"base": m64lib.headset, "plain": m64lib.load}[src]() if src in ("base", "plain") else Tas.load_movie(src)
m = N64()
m.movie(e)
M = sym("gMarioStates")
op, tm = 0x8033BAD0 if False else sym("sDelayedWarpOp"), sym("sDelayedWarpTimer")
old = -1
while m.polls <= b and m.vi < 60000:
    m.frame()
    if m.polls != old and m.polls >= a:
        old = m.polls
        fl = m.u32(M + 0x68)
        print(f"{old} {e[old - 1] if old and old <= len(e) else 0:08x} vi {m.vi} t {m.u32(sym('gGlobalTimer'))} L{m.s16(sym('gCurrLevelNum'))}.{m.s16(sym('gCurrAreaIndex'))} act {m.u32(M + 12):08x} "
              f"p ({m.f32(M + 0x3c):.0f},{m.f32(M + 0x40):.0f},{m.f32(M + 0x44):.0f}) v {m.f32(M + 0x54):.1f} vy {m.f32(M + 0x4c):.0f} yaw {m.s16(M + 0x2e)} "
              f"fl {m.f32(M + 0x70):.0f} type {m.u16(fl) if fl else -1:x} op {m.u16(op):x} tm {m.u16(tm)} snd {m.u8(sym('gSoundMode'))}", file=out, flush=True)
