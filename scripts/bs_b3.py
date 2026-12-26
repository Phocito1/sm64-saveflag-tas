"""S-10, RESEARCH ONLY (forced writes, L2): the blocks that opened the stage select in bs_tol.py, now all the way into Bowser 3 by controller input. Does Bowser behave and does Mario get control?
    python scripts/bs_b3.py <n> <log.jsonl of bs_tol>..."""
import json, pickle, sys
from bs_lib import *
from n64 import A, B, R, START, DR, DD
n64.DLL = ROOT / "external/n64headless/libn64.dll"
O = ROOT / "runs/bs"; todo, n = [], int(sys.argv[1])
for p in sys.argv[2:]:
    todo += [(int(j["a"], 16), bytes.fromhex(j["data"])) for j in map(json.loads, open(O / p)) if j["kind"] == "STAGE SELECT"][:n]
s, e = pickle.load(open(O / "v3_5040.pkl", "rb"))
m = N64(); m.load(s); m.movie(e)
while m.vi < 5110: m.frame()
st = m.save(); F, POOL = sym("gCurrSaveFileNum"), sym("gObjectPool")
BEH = 0x80000000 | (m.u32(sym("sSegmentTable") + 0x13 * 4) + (sym("bhvBowser") & 0xFFFFFF))
def press(b):
    m.pad(b | R)
    p = m.polls
    for _ in range(9):
        if m.polls > p: break
        m.frame()
    m.pad(R); p = m.polls
    for _ in range(9):
        if m.polls > p: break
        m.frame()
for a, d in todo + [(0x24AF20, bytes(8))]:
    m.load(st); m.movie(e); force(m, a, d); m.frame(16); m.pad(R)
    while m.vi < 5300 and m.s16(F) != 4: m.frame()
    sel = m.vi; m.frame(4)
    for _ in range(12):
        x = 34 - m.s16(LV)
        if not x: break
        press(DR | A | DD if x >= 12 else DR if x >= 8 else A | DD if x >= 2 else A)
    press(START); act, bow, ctl = [], [], None
    while m.vi < 6500:
        m.pad(R | (A if m.vi & 4 and ctl is None else 0)); m.frame()
        if m.s16(LV) == 34 and m.u32(G + 12) & 0x0C000000 == 0x0C000000 and ctl is None and m.vi > 5400: ctl = m.vi
        q = [m.u32(POOL + i * 0x260 + 0x14C) for i in range(240) if m.s16(POOL + i * 0x260 + 0x74) and m.u32(POOL + i * 0x260 + 0x20C) == BEH]
        if q and (not bow or bow[-1][1] != q[0]): bow.append((m.vi, q[0]))
    t = m.u32(T); m.frame(20)
    print(hex(a), d.hex(), "select", sel, "level", m.s16(LV), "control", ctl, "bowser actions", bow, "runs" if m.u32(T) > t else "STOPPED", "action", hex(m.u32(G + 12)), flush=True)
