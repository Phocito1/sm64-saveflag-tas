"""CHECKER for H-0004. Input only from power-on, no hooks, no states, recompilers left on: does the movie still hang?
Then dump the 39 commands behind the first stale display list from RDRAM."""
import json

from stale_lib import *

for clean in (True, False):
    if clean:
        continue
    e = [int(v, 16) for v in json.loads((ROOT / "runs/stale_vcutm_crash.json").read_text())["input"]]
    m = N64()
    m.movie(e)
    last, still = None, 0
    while still < 300 and m.polls < len(e):
        m.frame()
        t = m.u32(sym("gGlobalTimer"))
        still = still + 1 if t == last else 0
        last = t
    print("plain run: vi", m.vi, "poll", m.polls, "timer", last, "stalled VIs", still, "cpu pc", hex(m.reg(32) & 0xFFFFFFFF),
          "fault", hex(m.u32(sym("__osFaultedThread"))), "rsp halted", m.rsp_reg(33))
    seg = [m.u32(sym("sSegmentTable") + 4 * i) for i in range(16)]
    a = seg[7] + 0xC768
    print("target", hex(a), "seg5", hex(seg[5]), "seg7", hex(seg[7]), "seg8", hex(seg[8]))
    r = m.rdram(a, 39 * 8)
    c = m.read(a | 0x80000000, 39 * 8)
    print("RDRAM equals CPU view", r == c)
    for i in range(39):
        w0, w1 = (int.from_bytes(r[8 * i + 4 * k:8 * i + 4 * k + 4], "big") for k in (0, 1))
        print(f"{a + 8 * i:06x} {w0:08x} {w1:08x}")
