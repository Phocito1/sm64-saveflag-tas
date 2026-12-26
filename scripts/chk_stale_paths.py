"""CHECKER for H-0004, RESEARCH ONLY (forced warps). Full compare of the stale tree and of the display list bytes at the
real physical targets for each earlier path, read on the last frame before the draw and split into used bytes and padding."""
import hashlib

from stale_lib import *
from stale_sweep import goto

m = castle()
NODES = (0x80195F44, 0x80195F5C, 0x80195F78, 0x80195F98, 0x80195FB8, 0x80195FD8, 0x80195FF8, 0x80196018)


def used(a):
    t = m.u16(a)
    b = m.read(a, 0x20)
    if t == 0x2F:
        return b[:0x16]            # node + s16 radius
    if t == 0x1C:
        return b[:0x1C]            # node + dl + f32
    return b[:0x1E]                # node + dl + Vec3s


def report(tag):
    s = m.save()
    goto(m, 18)
    p = m.u32(TABLE + 4 * 0x37)
    u = b"".join(used(a) for a in NODES)
    raw = m.read(0x80195F44, 0xF4)
    ram = m.rdram()
    seg7 = m.u32(sym("sSegmentTable") + 28)
    d = b"".join(ram[seg7 + o:seg7 + o + 0x140] for o in (0xC768, 0xC728, 0xC6E8, 0xC6A8, 0xC670))
    h = lambda x: hashlib.sha1(x).hexdigest()[:10]
    print(f"{tag:32} slot {p:08x} seg7 {seg7:x} raw tree {h(raw)} used fields {h(u)} display list bytes {h(d)}"
          f" R head {m.u32(sym('sPoolListHeadR')):08x}", flush=True)
    return s


s0 = m.save()
report("first visit"); m.frame(60)
goto(m, 16, 1, 6); m.frame(60)
report("VCUtM death exit")
m.load(s0); goto(m, 6, 1, 0); m.frame(60); goto(m, 16, 1, 0); m.frame(60)
report("Castle")
m.load(s0); goto(m, 6, 1, 0); m.frame(60); goto(m, 9); m.frame(60); goto(m, 6, 1, 0); m.frame(60); goto(m, 16, 1, 0); m.frame(60)
report("Castle, BoB, Castle")
