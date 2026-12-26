"""RESEARCH ONLY (forced byte, L2). Set gDebugLevelSelect during the baseline's VCUtM visit and see where falling out leads.

    python scripts/debug_select.py <none|value hex> <poll to write> <stage number> <out prefix>
The byte goes to RDRAM only (uncached address), as an RSP DMA would. "none" is the control. Input before the stage select is the US 1 Key
movie with our headset menu in front (m64lib.headset). In the stage select: D-pad and B/A to reach the stage, then START.
"""
import sys

import rsp_vk  # noqa: F401  real pictures
import m64lib
from n64 import A, B, DR, DL, N64, START, pad, sym

value, at, stage, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
log = open(out + ".txt", "w")
DBG, FILE, LV, M, T = (sym(s) for s in ("gDebugLevelSelect", "gCurrSaveFileNum", "gCurrLevelNum", "gMarioStates", "gGlobalTimer"))
CMD = 0x8038BE28  # sCurrentCmd, static, from research/payload-analysis.md
m = N64()
e = m64lib.headset()
m.movie(e)


def show(tag):
    print(f"{tag} vi {m.vi} poll {m.polls} timer {m.u32(T)} level {m.s16(LV)} file {m.s16(FILE)} act {m.u32(M + 12):08x} "
          f"y {m.f32(M + 0x40):.0f} dbg cpu {m.u8(DBG):02x} rdram {m.rdram(DBG & 0xFFFFFF, 4)[0]:02x} cmd {m.u32(CMD):08x}", file=log, flush=True)


def shot(tag):
    w, h, px = m.image()
    rgb = bytes(px[i + k] for i in range(0, len(px), 4) for k in (2, 1, 0))
    rsp_vk.png(f"{out}_{tag}.png", w, h, rgb)


while m.polls < at:
    m.frame()
show("before")
if value != "none":
    m.w8(0xA0000000 | (DBG & 0x1FFFFFFF), int(value, 16))
    show("wrote")
key, end = None, m.vi + 700
while m.vi < end and m.s16(FILE) != 4:
    m.frame()
    k = (m.s16(LV), m.u8(DBG))
    if k != key:
        show("change")
    key = k
if m.s16(FILE) != 4:
    show("NO STAGE SELECT")
    shot("end")
    sys.exit()
show("STAGE SELECT")


def press(b):
    for v in (pad(b), 0):
        start = m.polls
        entries = [0] * (start + 40)
        entries[start:start + 1] = [v]
        m.movie(entries)
        while m.polls == start:
            m.frame()


for _ in range(30):
    press(0)
show("menu")
shot("menu")
while m.s16(LV) != stage:
    d = stage - m.s16(LV)
    press(DR if d >= 6 else DL if d <= -6 else A if d > 0 else B)
show("chosen")
shot("chosen")
press(START)
show("start")
m.movie([0] * (m.polls + 4000))
key, end = None, m.vi + 900
while m.vi < end:
    m.frame()
    k = (m.s16(LV), m.u32(CMD))
    if k != key and m.vi % 10 == 0:
        show("after")
        key = k
show("END")
shot("end")
