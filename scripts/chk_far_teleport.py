"""Checker for H-0005. RESEARCH ONLY, forced state (sWarpDest, then Mario's position are written).

Open gap named in the write-up: a throw matrix that still points into the per-frame graphics pool after rendering
was paused. Enter a level, put Mario on a fading warp, and look at every geo_process_object call: which object has
a throw matrix, does it point into the graphics pool in use this frame, and how far is the resulting cameraToObject.
    python scripts/chk_far_teleport.py <movie> <level> <node> <seed> <frames>
"""
import collections
import math
import sys

import far_lib as F
from n64 import N64, sym
from tas import Tas

movie, lvl, node, seed, frames = sys.argv[1], *(int(a, 0) for a in sys.argv[2:6])
m = N64()
base = Tas.load_movie(movie)
m.movie(base)
while m.polls < len(base):
    m.frame()
w = F.Watch(m)
m.recompiler(cpu=False, rsp=True)

GEO, HOOK, WARP = 0x8027B6C0 + 0x203C, sym("initiate_painting_warp"), sym("sWarpDest")
TRANS, POOLEND, DLHEAD = sym("gWarpTransition"), sym("gGfxPoolEnd"), sym("gDisplayListHead")
MARIO = sym("gMarioStates")
todo, kinds, stale, far = [1], collections.Counter(), [], (0, "")
calls = 0
off = 0


def hook(pc):
    global far, calls
    if pc & 0x1FFFFFFF == HOOK & 0x1FFFFFFF:
        if todo:
            todo.pop()
            for i, v in enumerate((1, lvl, 1, node)):
                m.w8(WARP + i, v)
            m.w32(WARP + 4, 0)
        return
    calls += 1
    o = m.reg(4) & 0xFFFFFFFF
    t = m.u32(o + 0x50)
    if not t:
        return
    global off
    off = max(off, max(abs(m.f32(t + 0x30 + 4 * i) - m.f32(o + 0xA0 + 4 * i)) for i in range(3)))
    head, end = m.u32(DLHEAD), m.u32(POOLEND)
    if F.OBJ <= t < F.OBJ + F.OBJ_N * F.OBJ_SIZE:
        kinds["object transform"] += 1
    elif end <= t < end + 0x2000:            # alloc_display_list takes memory from the end downwards
        kinds["current graphics pool"] += 1
    else:
        name = w.bhv(m.u32(o + 0x20C))
        kinds["other " + name] += 1
        if name != "bhvMario":
            stale.append((m.vi, name, hex(t), hex(end), [m.f32(t + 0x30 + 4 * i) for i in range(3)], [m.f32(o + 0xA0 + 4 * i) for i in range(3)]))


m.on_cpu([GEO, HOOK], hook)
seen, paused, placed, acts, warps = collections.Counter(), 0, 0, collections.Counter(), []
inputs = F.random_inputs(seed, frames) if seed else [0x80000000 if 30 < i < 160 and i % 10 < 2 else 0 for i in range(frames)]     # seed 0: A at the star select, then neutral, needed to teleport
m.movie([0] * m.polls + inputs)
start, last, idle = m.polls, -1, 0
arrived = None
while m.polls < start + frames and idle < 600:
    m.frame()
    if m.polls == last:
        idle += 1
        continue
    last, idle = m.polls, 0
    n = m.s16(sym("gCurrLevelNum"))
    seen[n] += 1
    paused += m.u8(TRANS + 3)
    acts[hex(m.u32(MARIO + 0x0C))] += 1
    if n == lvl:
        raw = m.read(F.OBJ, F.OBJ_N * F.OBJ_SIZE)
        warps = [F.OBJ + i * F.OBJ_SIZE for i in range(F.OBJ_N)
                 if raw[i * F.OBJ_SIZE + 0x75] & 1 and w.bhv(m.u32(F.OBJ + i * F.OBJ_SIZE + 0x20C)) == "bhvFadingWarp"]
        for i in range(F.OBJ_N):
            c = [m.f32(F.OBJ + i * F.OBJ_SIZE + 0x54 + 4 * k) for k in range(3)] if raw[i * F.OBJ_SIZE + 0x75] & 1 else [0] * 3
            d = math.sqrt(sum(v * v for v in c))
            if d > far[0]:
                far = (d, w.bhv(m.u32(F.OBJ + i * F.OBJ_SIZE + 0x20C)), m.vi)
        arrived = arrived or (m.polls if warps else None)
        since = m.polls - arrived if arrived else 0
        if warps and since > 90 and since % 150 < 3:              # stand on a fading warp for a moment
            a = warps[(since // 150) % len(warps)]
            for k in range(3):
                m.w32(MARIO + 0x3C + 4 * k, m.u32(a + 0xA0 + 4 * k))
            m.wf32(MARIO + 0x54, 0.0)
            placed += 1
tele = {k: v for k, v in acts.items() if k in ("0x1336", "0x1337")}
print(f"level {lvl} frames {dict(seen)} idle {idle} fading warps {len(warps)} placements {placed} "
      f"teleport action frames {tele} paused frames {paused}")
print(f"  geo_process_object calls {calls} throw matrix kinds {dict(kinds)}")
print(f"  stale or foreign pointers {len(stale)} {stale[:6]}")
print(f"  farthest object {far}; largest gap between throw matrix and object position {off}", flush=True)
