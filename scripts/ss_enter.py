"""S-11, RESEARCH ONLY (forced byte, L2): from the opened stage select into Bowser 3 by input; log Mario and the camera cutscene."""
import sys
from ss_play import *
def opened():
    """state with the stage select open (first frame with file 4)"""
    m = N64(); m.load(s); m.movie(e)
    while m.vi < 5110: m.frame()
    m.w32(0xA0000000 | 0x32D58C, 0x01000000)
    while m.s16(F) != 4 and m.vi < 5400: m.frame()
    return m, m.save()
SEL = [pad(DR | B | DU), 0, pad(DR | B | DU | START)]
if __name__ == "__main__":
    m, st = opened(); p0 = m.polls
    for w in (0, 1):
        for mash in (0, 1):
            m.load(st); base = e[:p0 + w] + SEL
            m.movie(base + [pad(A) if mash and i % 2 else 0 for i in range(3000)])
            last = None; CS, TX = sym("gCutsceneTimer"), sym("gDialogID")
            while m.vi < 6200:
                m.frame(); o = (m.s16(LV), m.s16(AR), hex(m.u32(G + 12)), m.s16(TX), m.s16(sym("gCurrPlayMode")) if "gCurrPlayMode" in n64.symbols() else 0)
                if o != last: print(w, mash, m.vi, m.polls, o, round(m.f32(G + 0x3C)), round(m.f32(G + 0x40)), round(m.f32(G + 0x44)), m.s16(G + 0x2E), flush=True); last = o
