"""Shared pieces of the state-machine explorer: one sample per controller poll, and the table of legal warp edges."""
import struct

import m64lib
from n64 import N64, sym
from seq_graph import parse

LEVELS = dict(castle_inside=6, castle_grounds=16, castle_courtyard=26, bits=21, bitfs=19, bitdw=17, bowser_1=30, bowser_2=33,
              bowser_3=34, vcutm=18, ddd=23, cotmc=28, totwc=29, wmotr=31, sa=20, pss=27, bob=9, wf=24, jrb=12, ccm=5, bbh=4, hmc=7,
              lll=22, ssl=8, sl=10, wdw=11, ttm=36, thi=13, ttc=14, rr=15, ending=25)
NAME = {"LEVEL_" + k.upper(): v for k, v in LEVELS.items()} | {"LEVEL_CASTLE": 6}
A_WARP = 0x8033B238   # sCurrPlayMode, D_80339ECA, sTransitionTimer, sTransitionUpdate, sWarpDest, D_80339EE0, op, timer, source (level_update.c:160-168)
A_AREA = sym("gCurrCourseNum") & ~3
SAVE = sym("gSaveBuffer")
LV, MENU, DLG, DEMO, CRED, FLT, M = (sym(s) for s in ("gCurrLevelNum", "gMenuMode", "gDialogID", "gCurrDemoInput", "gCurrCreditsEntry",
                                                     "__osFaultedThread", "gMarioStates"))
DBG = sym("gDebugLevelSelect")


class S:
    """One sample."""
    def __init__(s, m):
        b = m.read(A_WARP, 0x28)
        s.mode, _, s.trans = struct.unpack_from(">hhh", b, 0)
        s.type, s.dl, s.da, s.dn, s.darg = struct.unpack_from(">BBBBI", b, 0x10)
        s.special, s.op, s.optimer, s.src = struct.unpack_from(">hhhh", b, 0x18)
        s.level = m.s16(LV)
        c = m.read(sym("gCurrCourseNum") - 2, 14)
        s.course, s.act, s.area, s.saved, s.opt = struct.unpack_from(">hhhhh", c, 2)
        s.menu, s.dialog = m.s16(MENU), m.s16(DLG)
        s.flags = m.u32(SAVE + 8)
        s.action = m.u32(M + 12)
        s.demo, s.credits, s.dbg = m.u32(DEMO), m.u32(CRED), m.u8(DBG)

    def key(s):
        t = 0 if s.trans == 0 else (-1 if s.trans < 0 else 1)
        return (s.level, s.area, s.mode, s.op, t, s.menu, s.opt, s.type, s.special)

    def edge(s):
        return (s.level, s.area, s.type, s.dl, s.da, s.dn)

    def __str__(s):
        return (f"lvl {s.level} area {s.area} act {s.action:08x} mode {s.mode} trans {s.trans} type {s.type} dest {s.dl}/{s.da}/{s.dn:02x} "
                f"spec {s.special} op {s.op:02x} t {s.optimer} src {s.src:02x} menu {s.menu} opt {s.opt} dlg {s.dialog} flags {s.flags:08x}")


def legal_edges():
    """(level, area) -> set of (dest level, area, node) from the level scripts, plus the pause exit."""
    out = {}
    for name, areas in parse().items():
        if name == "_mario":
            continue
        for i, a in areas.items():
            e = out.setdefault((LEVELS[name], i), set())
            for v in list(a["warp"].values()) + list(a["paint"].values()):
                n = v[2] if isinstance(v[2], int) else None
                e.add((NAME[v[0]], int(v[1]), n))
            e.add((6, 1, 0x1F))
    return out


def poll_run(m, n_polls, each, stall=500):
    """Run until n_polls more polls were read. Calls each(sample). Returns False if the polls stop."""
    end, last, still = m.polls + n_polls, m.polls, 0
    while m.polls < end:
        m.frame()
        if m.polls == last:
            still += 1
            if still > stall:
                return False
            continue
        still, last = 0, m.polls
        each(S(m))
    return True


def fault(m):
    th = m.u32(FLT)
    if not th:
        return "no faulted thread"
    c = m.u32(th + 0x120)
    return f"fault id {m.u32(th + 0x14)} pc {m.u32(th + 0x11C):08x} ra {m.u32(th + 0x104):08x} code {c >> 2 & 31} bad {m.u32(th + 0x124):08x}"


def base_entries():
    return m64lib.load()
