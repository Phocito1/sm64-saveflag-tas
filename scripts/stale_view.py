"""RESEARCH ONLY (forced warp). For each input held through the level change, is any of the four objects in view on the
frame(s) where they exist?   python scripts/stale_view.py
Log per object draw test: game timer, object, x, camera-space position, result of obj_is_in_view."""
import sys

from stale_lib import *

m = castle()
enter(m)
while m.s16(sym("gCurrLevelNum")) == 16 and m.vi < 5000:
    prev = m.save()
    m.frame()
print("level number changed at vi", m.vi)
base = prev
m.recompiler(cpu=False, rsp=True)
PADS = {"none": (0,), "CL": (CL := 2,), "CR": (1,), "CU": (8,), "CD": (4,), "R": (0x10,), "L": (0x20,), "A": (0x8000,),
        "stick left": (0, -80, 0), "stick right": (0, 80, 0), "stick up": (0, 0, 80), "stick down": (0, 0, -80),
        "R+CL": (0x12,), "R+CR": (0x11,)}
stale = m.u32(TABLE + 4 * 0x37)
f3 = lambda a: tuple(round(m.f32(a + 4 * i), 1) for i in range(3))
for mode in ("held", "press each frame"):
    for name, p in PADS.items():
        m.load(base)
        m.recompiler(cpu=False, rsp=True)
        hits = []

        def hook(pc):
            obj = m.reg(4) & 0xFFFFFFFF if pc == SP_IN_VIEW else cur[0]
            if pc == SP_IN_VIEW:
                cur[0] = obj
            elif m.u32(obj + 0x14) == stale:
                hits.append((m.u32(sym("gGlobalTimer")), f"{obj:08x}", m.f32(obj + 0x20), f3(obj + 0x54), m.reg(2) & 1))

        cur = [0]
        m.on_cpu([SP_IN_VIEW, 0x8027D91C], hook)
        on = True
        for i in range(60):
            m.pad(*(p if on or mode == "held" else (0,)))
            t = m.u32(sym("gGlobalTimer"))
            m.frame()
            if m.u32(sym("gGlobalTimer")) != t:
                on = not on
        lk = sym("gLakituState")
        print(mode, name, "timer now", m.u32(sym("gGlobalTimer")), "seen", len(hits), "in view", sum(h[4] for h in hits),
              "yaw", hex(m.u16(lk + 0x9A)) if False else "")
        for h in hits:
            print("    ", h)
