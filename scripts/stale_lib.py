"""RESEARCH ONLY (forced state, L2 at best). Shared helpers for H-0004 (stale model 0x37 in VCUtM).

enter(m) writes the game's own delayed-warp variables, as level_trigger_warp(WARP_OP_WARP_OBJECT) does for the moat
pipe (node 0x05), and lets the game run its normal level change. Difference from a natural entry: Mario stands at the
intro spot instead of the pipe, and the fade-out transition is not started.
"""
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from n64 import N64, ROOT, sym  # noqa: E402
from tas import Tas  # noqa: E402

TABLE = sym("D_8033A160")
SP_IN_VIEW = 0x8027D518   # obj_is_in_view, from objdump of the matching build
TYPES = {0x001: "ROOT", 0x002: "ORTHO", 0x103: "PERSPECTIVE*", 0x004: "MASTER_LIST", 0x00A: "START", 0x00B: "LOD",
         0x10C: "SWITCH*", 0x114: "CAMERA*", 0x015: "TRANS_ROT", 0x016: "TRANS", 0x017: "ROT", 0x018: "OBJECT",
         0x019: "ANIM_PART", 0x01A: "BILLBOARD", 0x01B: "DISPLAY_LIST", 0x01C: "SCALE", 0x028: "SHADOW",
         0x029: "OBJECT_PARENT", 0x12A: "GENERATED*", 0x12C: "BACKGROUND*", 0x12E: "HELD_OBJ*", 0x02F: "CULLING"}


def castle(movie="castle_stereo", extra=0, **kw):
    m = N64(**kw)
    e = Tas.load_movie(ROOT / f"runs/{movie}.json")
    m.movie(e)
    while m.polls < len(e):
        m.frame()
    m.pad(0)
    m.frame(extra)
    return m


def enter(m, node=5, timer=20):
    m.w16(sym("sDelayedWarpOp"), 4)
    m.w16(sym("sDelayedWarpTimer"), timer)
    m.w16(sym("sSourceWarpNodeId"), node)
    m.w32(sym("sDelayedWarpArg"), 0)


def blocks(m):
    """Main pool blocks on the left side: (address of data, size)."""
    head = m.u32(sym("sPoolListHeadL"))
    out = []
    while head:
        prev = m.u32(head)
        if not 0x80000000 <= prev < 0x80800000:
            break
        out.append((prev + 16, head - prev - 16))
        head = prev
    return out[::-1]


def owner(m, a):
    segs = {i: (m.u32(sym("sSegmentTable") + 4 * i) | 0x80000000) for i in range(32)}
    for d, n in blocks(m):
        if d <= a < d + n:
            s = [f"seg{i:02x}" for i, v in segs.items() if v == d]
            return f"block {d:08x}+{n:x} off {a - d:x} {' '.join(s)}"
    r = m.u32(sym("sPoolListHeadR"))
    l = m.u32(sym("sPoolListHeadL"))
    if l <= a < r:
        return f"free (L {l:08x} R {r:08x}) off {a - l:x}"
    return f"outside L {l:08x} R {r:08x}"


def node(m, a):
    t, fl, prev, nxt, par, ch = struct.unpack(">HHIIII", m.read(a, 20))
    return (f"type {t:04x} {TYPES.get(t, 'default')} flags {fl:04x} prev {prev:08x} next {nxt:08x} "
            f"parent {par:08x} children {ch:08x}")


def hexdump(b, base=0):
    return "\n".join(f"  {base + i:08x} " + " ".join(f"{int.from_bytes(b[i + j:i + j + 4], 'big'):08x}"
                                                       for j in range(0, min(16, len(b) - i), 4))
                     for i in range(0, len(b), 16))
