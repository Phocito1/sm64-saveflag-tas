"""RESEARCH ONLY (reads a save state). What sits in RDRAM where the long DMA reads end, in the headless core.

    python scripts/rsp_fb_dump.py [wait]
"""
import sys

from rsp_lib import Case, RUNS, be32, symbolize
from n64 import sym, symbols

wait = int(sys.argv[1]) if len(sys.argv) > 1 else 31
for n in ("gFramebuffers", "gFramebuffer0", "gZBuffer", "gGfxPools", "gAudioHeap", "gGfxSPTaskYieldBuffer", "gGfxSPTaskOutputBuffer",
          "gGfxSPTaskStack", "gAudioCmdBuffers", "gHeadsetPanQuantization", "gObjectPool", "gMarioStates", "gControllers", "gPhysicalZBuffer",
          "gPhysicalFramebuffers", "sRenderingFramebuffer", "sRenderedFramebuffer", "sRenderingFrameBuffer", "sRenderedFramebuffer",
          "_framebuffersSegmentNoloadStart", "_framebuffersSegmentNoloadEnd", "_buffersSegmentNoloadStart", "_buffersSegmentNoloadEnd",
          "_mainSegmentStart", "_engineSegmentStart", "_goddardSegmentStart", "gSoundThread", "gSoundThreadStack", "D_80339CF0"):
    if n in symbols():
        print(f"{n} {sym(n):08x}")
c = Case(str(RUNS / "castle_headset.json"), wait)
r = c.m.rdram()
fb = 0x38F800
for i in range(3):
    b = r[fb + i * 0x25800:fb + (i + 1) * 0x25800]
    nz = [o for o in range(0, len(b), 640) if any(b[o:o + 640])]
    print(f"framebuffer {i} at {fb + i * 0x25800:06x}: nonzero lines {len(nz)} of 240", nz[:3], nz[-3:])
for a0 in (0x1D0C68, 0x1D3E68):
    for j in (0, 1, 2, 25):
        L = 0x1000 - 8 * j
        a = a0 + 8 * j + 255 * (L + 0xFF8)
        print(f"list end {a0:06x} step {j}: last row {a:06x}..{a + L:06x} {symbolize(a)}; fb {(a - fb) // 0x25800} line {(a - fb) % 0x25800 / 640:.1f}; head",
              " ".join(f"{be32(r, a + 4 * k):08x}" for k in range(6)), "| dispatch", " ".join(f"{be32(r, a + 0xC90 + 4 * k):08x}" for k in range(6)))
