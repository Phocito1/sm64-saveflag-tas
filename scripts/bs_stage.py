"""S-10, RESEARCH ONLY (one forced write, L2): 8 zero bytes over the test of gDebugLevelSelect in initiate_delayed_warp, then controller input: stage select -> Bowser 3 (or another stage).
    python scripts/bs_stage.py <stage> <video frames to watch> [picture prefix]"""
import pickle, sys
from bs_lib import *
from n64 import R
from bs_lib import n64 as N
want, watch = int(sys.argv[1]), int(sys.argv[2])
pre = sys.argv[3] if len(sys.argv) > 3 else None
N.DLL = ROOT / ("external/n64headless_vk/libn64.dll" if pre else "external/n64headless/libn64.dll")
s, e = pickle.load(open(ROOT / "runs/bs/v3_5040.pkl", "rb"))
m = N64(); m.load(s); m.movie(e)
while m.vi < 5126: m.frame()
force(m, 0x24AF20, bytes(8))
m.pad(R)
from n64 import A, B, R, START, DU, DD, DR, DL
def shot(tag):
    if pre:
        from rsp_vk import png
        w, h, px = m.image(); rgb = bytearray(w * h * 3); rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
        png(f"{pre}_{tag}.png", w, h, bytes(rgb))
def press(b):
    p = m.polls
    m.pad(b | R)
    
    for _ in range(30):
        if m.polls > p: break
        m.frame()
    m.pad(R); p = m.polls
    
    for _ in range(30):
        if m.polls > p: break
        m.frame()
last = None; F = sym("gCurrSaveFileNum")
def say(t=""):
    print(m.vi, m.polls, m.u32(T), "level", m.s16(LV), "file", m.s16(F), "act", hex(m.u32(G + 12)), "credits", hex(m.u32(CR)), t, flush=True)
while m.vi < 5400 and m.s16(F) != 4: m.frame()
say("stage select"); m.frame(4); shot("select")
n = 0
while m.s16(LV) != want and n < 40:
    n += 1
    d = want - m.s16(LV)
    press(DR | A | DD if d >= 12 else DR | A if d == 11 else DR if d >= 8 else A | DD if d >= 2 else A if d == 1 else DU if d > -8 else DL)
say("chosen"); press(START)
t0 = m.vi; q = None; st = sym("gMarioState")
while m.vi < t0 + watch:
    m.pad(R | (A if m.vi & 4 else 0))
    m.frame()
    o = (m.s16(LV), m.s16(AR), m.u32(G + 12), m.u32(CR))
    if o != q: say(f"state {m.u16(G + 0x18)} pos {m.f32(G + 0x3C):.0f} {m.f32(G + 0x40):.0f} {m.f32(G + 0x44):.0f}"); q = o; 
    if (m.vi - t0) % 300 == 0: shot(str(m.vi - t0))
say("end")



