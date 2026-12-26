"""RESEARCH ONLY (writes the save buffer, save state). What does one star flag change in memory and in the picture?

    python scripts/imm_star.py <warp level: 0 = stay in Castle Grounds> <VIs>
Real pictures. Same state twice: as it is, and with one star flag set in gSaveBuffer file A (course CCM, star 3) or another course. Prints which
parts of RDRAM differ afterwards, which framebuffer 1 lines differ, and the end of the audio command list.
"""
import collections
import sys

import rsp_vk  # noqa: F401
from n64 import N64, ROOT, sym
from tas import Tas

REG = [(0, 0x400, "vectors"), (0x400, 0x25C00, "depth buffer"), (0x25C00, 0x5C000, "0x25C00-0x5C000"), (0x5C000, 0x1C1000, "main pool"),
       (0x1C1000, 0x1CE000, "unzip"), (0x1CE000, 0x200000, "audio"), (0x200000, 0x207700, "stacks"), (0x207700, 0x207D00, "save buffer"),
       (0x207D00, 0x226B90, "gfx pools"), (0x226B90, 0x246000, "gfx output"), (0x246000, 0x33B000, "code, data, bss"),
       (0x33B000, 0x33D488, "Mario, HUD, input"), (0x33D488, 0x367000, "object pool"), (0x367000, 0x378800, "bss end"),
       (0x378800, 0x38F800, "engine"), (0x38F800, 0x3B5000, "framebuffer 0"), (0x3B5000, 0x3DA800, "framebuffer 1"), (0x3DA800, 0x400000, "framebuffer 2")]
vis = int(sys.argv[2])
m = N64()
e = Tas.load_movie(ROOT / "runs/castle_headset.json")
m.movie(e)
while m.polls < len(e):
    m.frame()
m.frame(60)
s = m.save()
SAVE = sym("gSaveBuffer")


def run(course, star, warp):
    m.load(s)
    if course is not None:
        a = SAVE + 0xC + course - 1
        m.w8(a, m.u8(a) | 1 << star - 1)
        m.w16(sym("gMarioStates") + 0xAA, 1)
        m.w16(sym("gHudDisplay") + 4, 1)
    m.frame(vis)
    r = m.rdram()
    return r, m.u32(sym("gGlobalTimer"))


base, t0 = run(None, None, 0)
again, t1 = run(None, None, 0)
print("same run twice identical", base == again, "timer", t0, t1, "num stars address check", m.s16(sym("gMarioStates") + 0xAA))
for name, c, st in (("CCM star 3 (penguin race)", 4, 3), ("CCM star 1", 4, 1), ("BoB star 1", 1, 1), ("JRB star 1", 3, 1)):
    r, t = run(c, st, 0)
    n = collections.Counter()
    for a in range(0, 0x400000, 4):
        if r[a:a + 4] != base[a:a + 4]:
            n[next(k for lo, hi, k in REG if lo <= a < hi)] += 1
    lines = [y for y in range(240) if r[0x3B5000 + 640 * y:0x3B5000 + 640 * y + 640] != base[0x3B5000 + 640 * y:0x3B5000 + 640 * y + 640]]
    sv = [a for a in range(0x207700, 0x207900) if r[a] != base[a]]
    print(name, "timer", t, "words changed", dict(n), "| framebuffer 1 lines", (lines[0], lines[-1], len(lines)) if lines else None,
          "| save bytes", [(hex(a), base[a], r[a]) for a in sv[:4]])
