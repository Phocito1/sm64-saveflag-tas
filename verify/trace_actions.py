"""Read-only: log every Mario action change in the US 1 Key movie between two polls.

    python verify/trace_actions.py <first_poll> <last_poll> <log.txt>
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

first, last = int(sys.argv[1]), int(sys.argv[2])
out = open(sys.argv[3], "w")
e = m64lib.load()
m = N64()
m.movie(e)
while m.polls < first:
    m.frame()
M, OBJ = sym("gMarioStates"), sym("gObjectPool")
bowser = sym("bhvBowser")
prev = None
while m.polls < last:
    p = m.polls
    m.frame()
    if m.polls == p:
        continue
    act = m.u32(M + 12)
    b = next((OBJ + i * 0x260 for i in range(240) if m.u32(OBJ + i * 0x260 + 0x20C) == bowser
              and m.s16(OBJ + i * 0x260 + 0x74)), None)
    bs = (m.u32(b + 0x14C), m.u32(b + 0x150), m.u32(b + 0x184)) if b else None
    key = (act, bs and bs[0], bs and bs[2], m.s16(sym("gDialogID")))
    if key != prev:
        bp = tuple(round(m.f32(b + 0xA0 + 4 * i)) for i in range(3)) if b else None
        print(f"vi {m.vi} poll {m.polls} act {act:08x} pos {tuple(round(m.f32(M + 0x3C + 4 * i)) for i in range(3))} "
              f"spd {m.f32(M + 0x54):.1f} bowser(act,sub,health) {bs} at {bp} dialog {m.s16(sym('gDialogID'))} "
              f"in {e[m.polls - 1] if m.polls <= len(e) else 0:08x}", file=out, flush=True)
    prev = key
