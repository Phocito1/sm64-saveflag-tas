"""RESEARCH ONLY (forced write, L2). After an input-only trigger, write the 8 payload bytes and watch for the ending.

    python scripts/check_payload.py <movie.json> <poll_to_write> <op hex or none> <log.txt> [vis]
R is held after the movie so the camera stays in the real map. "none" is the control: same run, no write.
"""
import sys

from n64 import N64, sym
from tas import Tas

movie, at, op, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], open(sys.argv[4], "w")
vis = int(sys.argv[5]) if len(sys.argv) > 5 else 2500
e = Tas.load_movie(movie) + [0x00100000] * 6000
m = N64()
m.movie(e)
while m.polls < at:
    m.frame()
M, OP, CRED, LV = sym("gMarioStates"), 0x8033B250, sym("gCurrCreditsEntry"), sym("gCurrLevelNum")
print("symbols", hex(sym("sDelayedWarpOp")), hex(sym("sDelayedWarpTimer")), file=out)


def show(tag):
    print(f"{tag} vi {m.vi} poll {m.polls} lvl {m.s16(LV)} area {m.s16(sym('gCurrAreaIndex'))} act {m.u32(M + 12):08x} credits {m.u32(CRED):08x} "
          f"block {m.read(OP, 8).hex()} timer {m.u32(sym('gGlobalTimer'))}", file=out, flush=True)


show("before")
if op != "none":
    m.w16(OP + 2, int(op, 16))
    m.w16(OP + 4, 1)
    show("wrote ")
start, key, frozen, last = m.vi, None, 0, -1
while m.vi < start + vis and frozen < 200:
    m.frame()
    t = m.u32(sym("gGlobalTimer"))
    frozen = frozen + 1 if t == last else 0
    last = t
    k = (m.s16(LV), m.u32(M + 12), m.u32(CRED))
    if k != key:
        show("change")
    key = k
show(f"end frozen {frozen}")
