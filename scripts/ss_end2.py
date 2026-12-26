"""S-11: the two lists that end on the picture 'The End' (stage 25 from the stage select): after the Grand Star of run <n>, and straight from the Vanish Cap level. Search from states of the run from power-on; the lists are then checked with ss_check.py.
    python scripts/ss_end2.py <run json> <out after the star> <out direct>"""
import json, sys
from bs_lib import *
from n64 import A, B, START, DU, DD, DR, DL, pad
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"; F, AR = sym("gCurrSaveFileNum"), sym("gCurrAreaIndex")
q = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]; m = N64(); m.movie(q + [0] * 3000)
while m.s16(F) != 4 or m.vi < 4000: m.frame()
m.frame(0) if 0 else None; p0 = m.polls; st = m.save(); print("select", m.vi, p0)
def first(st, base, seqs, p0, p1, name, note):
    for p in range(p0, p1):
        m.load(st); z = base[:p] + [0] * (p - len(base[:p])) + seqs; m.movie(z + [0] * 500); lim = p + len(seqs) + 60
        while m.polls < lim:
            m.frame()
            if m.s16(LV) == 25 and m.polls >= p + len(seqs) and m.s16(AR) == 1: break
        a = m.s16(LV); m.frame(30)
        if a == 25 and m.s16(LV) == 25: print("first poll", p, "VI", m.vi, name, flush=True); json.dump(dict(note=note, input=[f"{v:08x}" for v in z]), open(name, "w")); return
    print("none", name)
base = q[:p0]
first(st, base, [pad(DR | B | DU), 0, pad(B | START)], p0, p0 + 6, sys.argv[3], "S-11: stage select opened by input only, 'The End' (stage 25) chosen directly. No Bowser fight")
m.load(st); m.movie(q + [0] * 3000)
while m.polls < len(q) + 640: m.frame()
st2 = m.save(); print("after star", m.vi, m.polls)
first(st2, q, [pad(DL | A | START)], len(q) + 645, len(q) + 900, sys.argv[2], "S-11: stage select by input only, Bowser 3, Grand Star, then 'The End' (stage 25) from the second stage select")
