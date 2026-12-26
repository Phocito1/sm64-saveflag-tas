"""RESEARCH ONLY (RAM writes, L2): put Mario in a parallel universe and see what a natural sound's pan becomes.

    python search/mov_force_pan.py <base>
Selects the Fixed camera in the pause menu by input, holds R, jumps, then writes Mario's position (and, where
stated, Lakitu's focus speed). Prints cameraToObject, the pan the engine computes, every note's headset pan
fields, and RSP DMAs that no normal audio frame makes.
"""
import sys
from mov_common import *

FOCH = sym("gLakituState") + 0xA4


def engine_pan(x, z):
    ax, az = min(abs(x), 22000.0), min(abs(z), 22000.0)
    if x == 0 and z == 0:
        return 0.5
    if x >= 0 and ax >= az:
        return 1.0 - (44000.0 - ax) / (3.0 * (44000.0 - az))
    if x < 0 and ax > az:
        return (44000.0 - ax) / (3.0 * (44000.0 - az))
    return 0.5 + x / (6.0 * az)


def notes(m):
    """Notes whose headset pan fields are outside the table's real values."""
    p = m.u32(sym("gNotes"))
    out = []
    for i in range(min(m.u32(sym("gMaxSimultaneousNotes")), 32)):
        a = p + i * 0xC0
        if m.u8(a) & 0x80:
            r, l = m.u16(a + 0x0C), m.u16(a + 0x0E)
            if r not in (0, 16, 32, 48, 64) or l not in (0, 16, 32, 48, 64):
                out.append(f"n{i}:R{r:04x},L{l:04x}")
    return out


def odd_dma(log):
    return [e for e in log if e[3] > 0x7F8 or e[4]
            or (e[0] and not 0x1CE000 <= e[1] < 0x230000 and e[1] < 0x22A000)]


def select_fixed(t):
    t.step(START)
    t.step(0, n=12)
    for x, y in ((0, -128), (0, -128), (127, 0)):
        t.step(0, x, y)
        t.step(0)
    t.step(A)
    t.step(0, n=4)


if __name__ == "__main__":
    t = base(sys.argv[1])
    m = t.m
    t.step(0, n=10)
    # The castle pause menu has no camera option (only courses do), so select Fixed by a RAM write here.
    m.w16(sym("sSelectionFlags"), m.u16(sym("sSelectionFlags")) & ~4)
    print("after menu", St(t), "selection flags", hex(m.u16(sym("sSelectionFlags"))), "sound mode", t.sound_mode)
    t.step(R, n=20)
    print("R held", St(t), "yaw", m.s16(sym("gLakituState") + 0x7C))
    s = t.save()
    MX = MARIO + 0x3C
    D = 65536.0
    tests = [("control, no move", [(0, 0)] * 6, None),
             ("1 PU -x, focus speed normal", [(-1, 0)] * 4, None),
             ("1 PU each diagonal, focus frozen", [(-1, 1)] * 6, 0.0),
             ("1 PU each diagonal, focus frozen", [(-1, -1)] * 6, 0.0),
             ("1 PU each diagonal, focus frozen", [(1, 1)] * 6, 0.0),
             ("1 PU each diagonal, focus frozen", [(1, -1)] * 6, 0.0),
             ("2 PU -x 1 -z, focus frozen", [(-2, -1)] * 6, 0.0),
             ("two directions, no focus write", [(12, 0), (12, -12), (12, -24), (12, -36)], None),
             ("two directions, no focus write, mirrored", [(12, 0), (12, 12), (12, 24), (12, 36)], None)]
    for name, steps, foc in tests:
        t.load(s)
        print("==", name)
        x0, y0, z0 = t.pos
        t.step(R | A)
        m.dma_log(True)
        for k, (dx, dz) in enumerate(steps):
            m.wf32(MX, x0 + D * dx)
            m.wf32(MX + 8, z0 + D * dz)
            if foc is not None and k == 0:
                m.wf32(FOCH, foc)
            try:
                t.step(R | A)
            except RuntimeError as e:
                print("   GAME STOPPED:", e)
                break
            m.frame(1)   # let this frame's rendering finish (one game frame is two VIs)
            q = St(t)
            f = [m.f32(sym("gLakituState") + 0x80 + 4 * i) for i in range(3)]
            odd = odd_dma(m.dma_log(True))
            print(f"  ({dx},{dz}) act {q.act:08x} pos({q.pos[0]:.0f},{q.pos[1]:.0f},{q.pos[2]:.0f}) "
                  f"c2o({q.cam[0]:.0f},{q.cam[1]:.0f},{q.cam[2]:.0f}) foc({f[0]:.0f},{f[2]:.0f}) "
                  f"pan {engine_pan(q.cam[0], q.cam[2]):.3f} notes {notes(m)} odd {len(odd)}"
                  + (" %s %06x<%04x len %03x cnt %d skip %d" % (("W" if odd[0][0] else "R",) + odd[0][1:6]) if odd else ""),
                  flush=True)
