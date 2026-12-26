"""RESEARCH ONLY (observation; the probe restores RDRAM). Residency of target lines per task type and event, with a control:
the stack word at sp, which the running thread has just used."""
import random
from pay_lib import *
from pay_more import CUR
from pay_targets import CR, W, WD

LINES = {"sDelayedWarpOp": W, "sWarpDest": WD, "sCurrPlayMode": 0x8033B238, "mario.action": M + 8,
         "gCurrCreditsEntry": CR, "sCurrentCmd": CUR, "vectors": 0x80000000, "vector 180": 0x80000180}
START, END, WB = sym("osSpTaskStartGo"), sym("handle_sp_complete"), sym("osWritebackDCacheAll")
m = castle(extra=60)
cnt, order = {}, []
typ = ["?"]


def hook(pc):
    pc |= 0x80000000
    if pc == WB:
        order.append("WBINV")
        return
    if pc == START:
        typ[0] = {1: "gfx", 2: "audio"}.get(m.u32(m.reg(4) & 0xFFFFFFFF), "?")
    ev = ("start " if pc == START else "end ") + typ[0]
    order.append(ev)
    for n, a in list(LINES.items()) + [("(sp, control)", m.reg(29) & 0xFFFFFFFF)]:
        c = cnt.setdefault((mode, ev, n), [0, 0])
        c[0] += 1
        c[1] += resident(m, a)


rng = random.Random(7)
for mode in ("idle", "moving"):
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu([START, END, WB], hook)
    for i in range(120):
        if mode == "moving":
            m.pad(rng.choice([0, 0x8000, 0x2000, 0x4000]), rng.randint(-80, 80), rng.randint(-80, 80))
        m.frame(2)
print("event order", order[:24])
evs = sorted({k[:2] for k in cnt})
print(f"{'line':20s}" + "".join(f"{a[:4]} {b:12s}" for a, b in evs))
for n in list(LINES) + ["(sp, control)"]:
    print(f"{n:20s}" + "".join(f"{cnt[a, b, n][1]:4d}/{cnt[a, b, n][0]:<12d}" for a, b in evs))
