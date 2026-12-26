"""S-11, RESEARCH ONLY (forced byte, L2): stage select -> Bowser 3 -> v3's own Bowser 3 input, shifted. Finds which shift finishes.
    python scripts/ss_play.py ref                      v3's own fight, reference track
    python scripts/ss_play.py try <from> <to>          shifts (poll of the new entry minus poll of v3's entry is added)"""
import json, pickle, sys
from bs_lib import *
from n64 import A, B, R, START, DU, DD, DR, DL, pad
n64.DLL = ROOT / "external/n64headless/libn64.dll"
O = ROOT / "runs/ss"
s, e = pickle.load(open(ROOT / "runs/bs/v3_5040.pkl", "rb"))
F, D, OBJ = sym("gCurrSaveFileNum"), 0x8032D58C, sym("gObjectPool")
E3 = 4157                                   # poll at which v3 enters Bowser 3
def row(m):
    return m.vi, m.polls, m.s16(LV), hex(m.u32(G + 12)), round(m.f32(G + 0x3C)), round(m.f32(G + 0x40)), round(m.f32(G + 0x44)), m.s16(G + 0x2E), round(m.f32(G + 0x54), 1)
def follow(m, end, log=None, every=10):
    last = None; star = None
    while m.vi < end:
        m.frame(); a = m.u32(G + 12)
        if a != last or m.vi % every == 0:
            if log is not None: log.append(row(m))
        last = a
        if a == 0x1909: return m.vi
        if m.s16(LV) != 34 and m.polls > E3 + 40 and log is None: return None
    return None
if __name__ == "__main__":
    m = N64(); m.load(s); m.movie(e)
    if sys.argv[1] == "ref":
        m.frame(8795 - m.vi); L = []; print("star", follow(m, 12000, L)); json.dump(L, open(O / "ref.json", "w"))
        acts = [x for i, x in enumerate(L) if not i or L[i - 1][3] != x[3]]
        for x in acts: print(*x)
        sys.exit()
    while m.vi < 5110: m.frame()
    m.w32(0xA0000000 | 0x32D58C, 0x01000000)
    while m.s16(F) != 4 and m.vi < 5400: m.frame()
    print("file 4 at", m.vi, m.polls, "level", m.s16(LV)); st = m.save()
    best = None
    for w in range(0, 3):                    # first poll of the presses
        m.load(st); q = e[:m.polls + 1 + w] ; q += [pad(DR | B | DU), 0, pad(DR | B | DU | START)] + [0] * 6000
        m.movie(q)
        while m.s16(LV) == 18 and m.vi < 5400 or m.s16(sym("gCurrAreaIndex")) != 1 and m.vi < 5500: m.frame()
        while m.vi < 5500 and not (m.s16(LV) == 34 and m.u32(G + 12)) : m.frame()
        print("wait", w, "->", row(m))
