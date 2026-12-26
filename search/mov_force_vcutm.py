"""RESEARCH ONLY (RAM writes, L2): the PU sound test in Vanish Cap Under the Moat and after its exit to Castle Grounds.

    python search/mov_force_vcutm.py <base> vcutm|exit
Forced: Mario's position (VCUtM warp, parallel universes, the fall out of the level); focus speed only where stated.
By input: Fixed camera chosen in the VCUtM pause menu, holding R, walking to turn the view, the jump (sound).
Every pan argument given to note_set_vel_pan_reverb is logged. If the game stops, the faulted thread is printed.
"one diagonal PU" puts Mario at an offset and keeps him there. "path" moves him by V units per game frame, first n
frames in direction e1, then k frames in e2, as a run with that speed would.
"""
import math
import struct
import sys
from mov_common import *
from mov_force_pan import engine_pan, notes, select_fixed

MX = MARIO + 0x3C
LK = sym("gLakituState")
FOCH = LK + 0xA4
D = 65536.0


def put(m, x, y, z):
    m.wf32(MX, x)
    if y is not None:
        m.wf32(MX + 4, y)
    m.wf32(MX + 8, z)


def fault(m):
    th = m.u32(sym("__osFaultedThread"))
    if not th:
        return "no faulted thread"
    pc, cause, fp = m.u32(th + 0x11C), m.u32(th + 0x120), m.u32(th + 0x12C)
    fn = max(((a, n) for n, a in symbols().items() if a <= pc), default=(0, "?"))
    return f"faulted thread id {m.u32(th + 0x14)} pc {pc:08x} in {fn[1]} cause code {cause >> 2 & 31} fpcsr {fp:08x}"


def step(t, buttons, limit=30):
    """One game frame, or False when the game has stopped polling."""
    m = t.m
    start = m.polls
    m.pad(buttons, 0, 0)
    for _ in range(limit):
        m.frame()
        if m.polls != start:
            t.log.append(pad(buttons))
            return True
    return False


def view(t):
    f = [t.m.f32(LK + 0x80 + 4 * i) for i in range(3)]
    p = [t.m.f32(LK + 0x8C + 4 * i) for i in range(3)]
    return math.degrees(math.atan2(f[0] - p[0], f[2] - p[2]))


def trial(t, s, name, offs, foc):
    m = t.m
    t.load(s)
    x0, y0, z0 = t.pos
    pans = []
    step(t, R | A)
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu([sym("note_set_vel_pan_reverb")],
             lambda pc: pans.append(struct.unpack(">f", struct.pack(">I", m.reg(6) & 0xFFFFFFFF))[0]))
    print("==", name, "| view yaw %.1f deg, camera (%.0f,%.0f)" % (view(t), *St(t).lpos[::2]), flush=True)
    for k, (dx, dz) in enumerate(offs):
        put(m, x0 + dx, None, z0 + dz)
        if foc is not None and k == 0:
            m.wf32(FOCH, foc)
        pans.clear()
        alive = step(t, R | A)
        if alive:
            m.frame(1)
        q = St(t)
        bad = [round(p, 3) for p in pans if p <= -0.1]
        print(f"  ({dx / D:.2f},{dz / D:.2f})PU L{q.lev} {q.act:08x} c2o({q.cam[0]:.0f},{q.cam[2]:.0f}) "
              f"camera({q.lpos[0]:.0f},{q.lpos[2]:.0f}) engine pan {engine_pan(q.cam[0], q.cam[2]):.3f} | note pans "
              f"{len(pans)} min {min(pans or [9]):.3f} bad {len(bad)} {sorted(set(bad))[:4]} {notes(m)}", flush=True)
        if not alive:
            print("   GAME STOPPED:", fault(m), flush=True)
            break
    m.on_cpu([], None)
    m.recompiler(cpu=True, rsp=True)


def path(v, a1, n, turn, k):
    """Offsets for n frames at speed v along yaw a1 (degrees), then k frames along a1 + turn."""
    out, x, z = [], 0.0, 0.0
    for i in range(n + k):
        a = math.radians(a1 + (turn if i >= n else 0))
        x, z = x + v * math.sin(a), z + v * math.cos(a)
        out.append((x, z))
    return out


def suite(t, s):
    trial(t, s, "control, stays in the map", [(0, 0)] * 3, None)
    for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        trial(t, s, f"one diagonal PU ({a},{b}), focus free", [(a * D, b * D)] * 3, None)
    for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        trial(t, s, f"one diagonal PU ({a},{b}), focus frozen by RAM write", [(a * D, b * D)] * 3, 0.0)
    v = 4 * D * math.sqrt(2)
    for turn in (90, -90):
        trial(t, s, f"path, 1 diagonal PU per quarter step (speed {v:.0f}), turn {turn}, focus free",
              path(v, 45, 4, turn, 3), None)


if __name__ == "__main__":
    t = base(sys.argv[1])
    m = t.m
    for _ in range(120):
        put(m, -3379.0, -815.0, -2025.0)
        t.step(0)
        if t.level != 16:
            break
    t.step(0, n=100)
    for i in range(80):
        t.step(A if i % 2 else 0)
    t.step(0, n=60)
    print("in level:", St(t), "flags", hex(m.u16(sym("sSelectionFlags"))))
    select_fixed(t)
    print("after pause menu:", St(t), "flags", hex(m.u16(sym("sSelectionFlags"))), "sound mode", t.sound_mode)
    if sys.argv[2] == "exit":
        put(m, 0.0, -6400.0, 4096.0)   # just above the death floor
        for i in range(500):
            t.step(R)
            if t.level == 16 and i > 150:
                break
        print("back:", St(t), "flags", hex(m.u16(sym("sSelectionFlags"))))
    t.step(R, n=20)
    for i in range(41):   # turn the view by input: camera held by R, Mario walks sideways
        off = view(t) % 90
        if 17 <= off <= 28 or 62 <= off <= 73:
            break
        t.step(R, 60, 0)
    t.step(R, n=25)
    print("ready:", St(t), "view yaw %.1f" % view(t), "after", i, "walking frames")
    suite(t, t.save())
