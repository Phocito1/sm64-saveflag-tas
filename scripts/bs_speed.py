"""S-10: highest |forward speed| and distance per level in run v3 after the write (input only from a state of the run, plain core), and floors that rise under Mario. Read only.
    python scripts/bs_speed.py"""
import pickle
from bs_lib import *
n64.DLL = ROOT / "external/n64headless/libn64.dll"
s, e = pickle.load(open(ROOT / "runs/bs/v3_5040.pkl", "rb"))
m = N64(); m.load(s); m.movie(e); best = {}
while m.vi < 11030:
    m.frame(); k = (m.s16(LV), m.s16(AR)); v = m.f32(G + 0x54); p = max(abs(m.f32(G + 0x3C)), abs(m.f32(G + 0x44)))
    b = best.setdefault(k, [0, 0, 0, m.vi]); 
    if abs(v) > abs(b[0]) and abs(v) < 1e12: b[0], b[1] = v, m.vi
    if p < 1e12: b[2] = max(b[2], p)
for k, b in best.items(): print("level", k, "from VI", b[3], "fastest forwardVel", round(b[0], 1), "at VI", b[1], "largest |x| or |z|", round(b[2], 1))
print("end", m.vi, obs(m))
