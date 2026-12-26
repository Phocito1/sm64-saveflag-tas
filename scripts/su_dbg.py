"""S-05 debug (states used, L2): what stops the game in the frame after leg 1?   python scripts/su_dbg.py <plans.jsonl> <line>"""
import json
import sys
from su_gen import Gen2, F
from mov_vc_try import aim
from n64 import sym, B

j = [json.loads(s) for s in open(sys.argv[1])][int(sys.argv[2])]
pl = j["plans"][0]
g = Gen2()
g.prefix(pl, 2222)
t, m = g.t, g.t.m
keep = Gen2.go
try:
    g.branch(pl, 0)
    print("branch ok", g.poll())
except RuntimeError as e:
    print("stopped", e)
s = g.mid
M = sym("gMarioStates")
for name, inp in (("aim yaw2", None), ("neutral", (F.R, 0, 0)), ("no R", (0, 0, 0)), ("B", (F.R | B, 0, 0)), ("A", (F.R | 0x8000, 0, 0))):
    t.load(s)
    b, x, y = inp or (F.R, *aim(t, pl["yaw2"]))
    m.pad(b, x, y)
    m.dma_log(True)
    print("==", name, "polls", m.polls)
    p0 = m.polls
    for i in range(14):
        m.frame()
        odd = [d for d in m.dma_log(True) if d[4]]
        print(f"  vi {m.vi} poll {m.polls - p0} timer {m.u32(sym('gGlobalTimer'))} p ({m.f32(M + 0x3c):.0f},{m.f32(M + 0x40):.0f},{m.f32(M + 0x44):.0f}) act {m.u32(M + 12):08x} v {m.f32(M + 0x54):.0f} odd {odd[:2]} rsp halted {m.rsp_reg(33)} pc {m.rsp_reg(32):x} "
              f"cause {m.u32(sym('gMainThread') + 0x120) if 'gMainThread' in sym.__globals__['symbols']() else 0:x}")
        if m.polls - p0 >= 4:
            break
