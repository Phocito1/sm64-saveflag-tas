"""CHECKER for H-0004. Does any camera history or button combination change what the stale tree feeds the RSP?

    python scripts/chk_stale_cam.py natural     input only up to poll 1845 of the 2016 movie, then branch on poll 1858
    python scripts/chk_stale_cam.py forced      RESEARCH ONLY: forced warp after different camera button histories"""
import collections
import hashlib
import json
import sys

from stale_lib import *

GT, LV = sym("gGlobalTimer"), sym("gCurrLevelNum")
C = dict(CL=2, CR=1, CU=8, CD=4)
KEYS = {0x0700C768, 0x0700C728, 0x0700C6E8, 0x0700C6A8, 0x0700C670}
raw = (ROOT / "external/movies/us-1key-2016/Super Mario 64 (U) 1key.m64").read_bytes()
data = [int.from_bytes(raw[0x400 + 4 * i:0x404 + 4 * i], "big") for i in range(2400)]


def watch(m, stale, step, limit=90):
    """Run until the timer stalls 30 VIs or `limit` VIs pass. Returns (views, hang, commands, hash, resolved)."""
    seen, cmds, hot, cur = [], [], [False], [0]

    def cpu(pc):
        if pc == SP_IN_VIEW:
            cur[0] = m.reg(4) & 0xFFFFFFFF
        elif m.u32(cur[0] + 0x14) == stale:
            seen.append((m.u32(GT), round(m.f32(cur[0] + 0x20)), m.reg(2) & 1))

    def rsp(pc, ins):
        if pc == 0x9C:
            w0, w1 = m.rsp_reg(25), m.rsp_reg(24)
            if w0 == 0x06000000 and w1 in KEYS and m.s16(LV) == 18:
                hot[0] = True
            if hot[0] and len(cmds) < 3000:
                cmds.append((w0, w1))

    m.recompiler(cpu=False, rsp=False)
    m.on_cpu([SP_IN_VIEW, 0x8027D91C], cpu)
    m.on_rsp(rsp)
    last, still = None, 0
    for i in range(limit):
        step(i)
        m.frame()
        t = m.u32(GT)
        still = still + 1 if t == last else 0
        last = t
        if still >= 30:
            break
    m.on_cpu([], None)
    m.on_rsp(None)
    views = [x for _, x, v in seen if v]
    return views, sorted({t for t, _, _ in seen}), still >= 30, len(cmds), hashlib.sha1(repr(cmds).encode()).hexdigest()[:10]


mode = sys.argv[1]
if mode == "natural":
    j = json.loads((ROOT / "runs/stale_vcutm_crash.json").read_text())
    e = [int(v, 16) for v in j["input"]]
    print("crash movie vs 2016 movie, differing polls:", [(i, hex(a), hex(b)) for i, (a, b) in enumerate(zip(e, data)) if a != b], len(e))
    m = N64()
    m.movie(data)
    while m.polls < 1856:
        m.frame()
    s, stale = m.save(), m.u32(TABLE + 4 * 0x37)
    combos = [n for n in range(16)] + [0x12, 0x11, 0x18, 0x14, 0x8002, 0x2002, 0x1002, 0x22]
    for c in combos:
        m.load(s)
        d = list(data)
        d[1858] |= c << 16
        m.movie(d)
        r = watch(m, stale, lambda i: None, 100)
        print(f"poll 1858 |= {c:04x}", r, flush=True)
else:
    m = castle()
    s0, stale = m.save(), m.u32(TABLE + 4 * 0x37)
    HIST = {"none": [], "R (Mario cam)": [0x10], "C-down": [4], "C-down x2": [4, 4], "C-up": [8], "C-left x1": [2], "C-left x2": [2, 2],
            "C-right x1": [1], "C-right x2": [1, 1], "R, C-down": [0x10, 4]}
    for name, seq in HIST.items():
        m.load(s0)
        m.recompiler(cpu=True, rsp=True)
        for b in seq:
            m.pad(b); m.frame(6); m.pad(0); m.frame(20)
        m.frame(30)
        enter(m)
        while m.s16(LV) == 16:
            p = m.save()
            m.frame()
        for held in (0, 2, 1, 4, 8, 0x10):
            m.load(p)
            r = watch(m, stale, lambda i: m.pad(held), 100)
            print(f"{name:15} then hold {held:02x}", r, flush=True)
