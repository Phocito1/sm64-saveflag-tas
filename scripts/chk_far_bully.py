"""Checker for H-0005. RESEARCH ONLY, forced state (sWarpDest and one object's forward speed are written).

Question: is object_step really a bound? Give one bully in LLL a huge forward speed once, as bully_knock_back_mario
could from a fast Mario, and log where it goes, its cameraToObject, whether it is still rendered, and every note pan.
    python scripts/chk_far_bully.py <movie> <level> <behaviour> <speed> <frames>
"""
import sys

import far_lib as F
from n64 import N64, sym
from tas import Tas

movie, lvl, target, speed, frames = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), int(sys.argv[5])
m = N64()
base = Tas.load_movie(movie)
m.movie(base)
while m.polls < len(base):
    m.frame()
w = F.Watch(m)
w.attach()
HOOK, WARP, MARIO = sym("initiate_painting_warp"), sym("sWarpDest"), sym("gMarioStates")
todo = [1]


def hook(pc):
    if pc & 0x1FFFFFFF == HOOK & 0x1FFFFFFF:
        if todo:
            todo.pop()
            for i, v in enumerate((1, lvl, 1, 0x0A)):
                m.w8(WARP + i, v)
            m.w32(WARP + 4, 0)
    else:
        w.on_pan(pc)


m.on_cpu([F.SET_PAN, HOOK], hook)
m.movie([0] * m.polls + [0x80000000 if 30 < i < 160 and i % 10 < 2 else 0 for i in range(frames)])
start, last, idle, obj, hit = m.polls, -1, 0, None, None
big = 0
while m.polls < start + frames and idle < 600:
    m.frame()
    if m.polls == last:
        idle += 1
        continue
    last, idle = m.polls, 0
    w.scan()
    t = m.polls - start
    if t == 260:
        for i in range(F.OBJ_N):
            a = F.OBJ + i * F.OBJ_SIZE
            if m.u16(a + 0x74) & 1 and w.bhv(m.u32(a + 0x20C)) == target:
                obj = a
                # bring Mario next to it so that it is inside its drawing distance
                for k in range(3):
                    m.w32(MARIO + 0x3C + 4 * k, m.u32(a + 0xA0 + 4 * k))
                m.wf32(MARIO + 0x3C, m.f32(a + 0xA0) + 600.0)
                break
        print("object", obj and hex(obj), flush=True)
    if obj and t == 275:
        m.wf32(obj + 0xB8, speed)
        m.w32(obj + 0x134, 1 << 15)           # INT_STATUS_INTERACTED: the bully then plays its own hit sound and enters knockback
        hit = t
    if hit and t <= hit + 25:
        pos = [round(m.f32(obj + 0xA0 + 4 * k)) for k in range(3)]
        cam = [round(m.f32(obj + 0x54 + 4 * k)) for k in range(3)]
        big = max(big, max(map(abs, pos)))
        print(t, "pos", pos, "cam", cam, "speed", round(m.f32(obj + 0xB8)), "rendered", m.u16(obj + 0x02) & 1,
              "far-away flag", m.u16(obj + 0x74) >> 1 & 1, "active", m.u16(obj + 0x74) & 1)
print("largest coordinate", big, "bad pans", len(w.bad), w.bad[:4], "idle", idle, "level", m.s16(sym("gCurrLevelNum")))
print(F.summary(w.report()), flush=True)
