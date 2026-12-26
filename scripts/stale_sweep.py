"""RESEARCH ONLY (forced warps). Enter every level from the castle lobby and look for stale model use.

    python scripts/stale_sweep.py            all levels, chain Castle Grounds -> Castle -> level
    python scripts/stale_sweep.py paths      stale address of 0x37 in VCUtM for several earlier paths
Warps: one warp node of the current area is rewritten in RAM and the game's own delayed warp code uses it."""
import json
import sys

from stale_lib import *

LV = dict(bbh=4, ccm=5, castle_inside=6, hmc=7, ssl=8, bob=9, sl=10, wdw=11, jrb=12, thi=13, ttc=14, rr=15, castle_grounds=16,
          bitdw=17, vcutm=18, bitfs=19, sa=20, bits=21, lll=22, ddd=23, wf=24, castle_courtyard=26, pss=27, cotmc=28,
          totwc=29, bowser_1=30, wmotr=31, bowser_2=33, bowser_3=34, ttm=36)
NAME = {v: k for k, v in LV.items()}
LOADS = json.loads((ROOT / "runs/stale_audit.json").read_text())
GT = sym("gGlobalTimer")
DLTYPES = {0x15, 0x16, 0x17, 0x19, 0x1A, 0x1B, 0x1C}


def table(m): return [m.u32(TABLE + 4 * i) for i in range(256)]


def goto(m, level, area=1, node_=0x0A, limit=2500):
    """Forced warp. Returns the model table as it was before the change."""
    n = m.u32(m.u32(sym("gCurrentArea")) + 0x14)
    m.w8(n + 1, level); m.w8(n + 2, area); m.w8(n + 3, node_)
    old = table(m)
    enter(m, node=m.u8(n), timer=2)
    for i in range(limit):
        m.pad(0x8000 if i // 4 % 2 else 0)
        m.frame()
        if m.s16(sym("gCurrLevelNum")) == level and m.u32(sym("gCurrentArea")) and m.u32(sym("gMarioObject")):
            m.pad(0)
            return old
    raise RuntimeError(f"no arrival in {NAME.get(level)}: level {m.s16(sym('gCurrLevelNum'))} timer {m.u32(GT)} vi {m.vi}")


def seg_ok(m, bl, p):
    s, off = p >> 24 & 0xF, p & 0xFFFFFF
    if p >> 24 >= 0x20:
        return True
    a = (m.u32(sym("sSegmentTable") + 4 * s) + off) | 0x80000000
    return s == 9 or any(d <= a < d + n for d, n in bl) and a < m.u32(sym("sPoolListHeadL"))


def dls(m, a, seen, out):
    first = a
    while 0x80000000 <= a < 0x80400000 and a not in seen and len(seen) < 400:
        seen.add(a)
        if m.u16(a) in DLTYPES and m.u32(a + 0x14):
            out.append(m.u32(a + 0x14))
        if m.u32(a + 0x10):
            dls(m, m.u32(a + 0x10), seen, out)
        a = m.u32(a + 8)
        if a == first:
            break


def objects(m):
    base = sym("gObjectPool")
    for i in range(240):
        o = base + i * 0x260
        if m.u16(o + 0x74) & 1:
            yield o


def check(m, name, old, frames=45):
    new = table(m)
    own = set(LOADS[name])
    persist = 0x800FA1D0
    stale = {p: i for i, p in enumerate(new) if p and p >= persist and i not in own}
    miss = {i for i, p in enumerate(new) if p == 0 and i in own}
    bl = blocks(m)
    badseg = []
    for i in sorted(own):
        out = []
        if new[i]:
            dls(m, new[i], set(), out)
        b = [hex(p) for p in out if not seg_ok(m, bl, p)]
        if b:
            badseg.append((hex(i), b[:3], len(b)))
    uses = {}
    last = m.u32(GT)
    for k in range(frames * 3):
        for o in objects(m):
            p = m.u32(o + 0x14)
            if p in stale:
                uses.setdefault((hex(stale[p]), hex(m.u32(o + 0x20C))), [m.u32(GT), 0, m.u16(o + 2) & 0x11])[1] += 1
        m.frame()
    adv = m.u32(GT) - last
    print(f"{name:17} 0x37 -> {new[0x37]:08x} own={0x37 in own} stale ids {len(stale)} null own ids {miss} frames run {adv}"
          f" stale use {uses} own models with display lists outside loaded data {badseg}", flush=True)


if __name__ == "__main__":
    m = castle()
    if len(sys.argv) > 1:
        def vc(tag):
            s = m.save()
            goto(m, 18)
            p = m.u32(TABLE + 4 * 0x37)
            print(f"{tag:55} slot {p:08x} L {m.u32(sym('sPoolListHeadL')):08x} seg5 {m.u32(sym('sSegmentTable') + 20):x} seg7 "
                  f"{m.u32(sym('sSegmentTable') + 28):x} {node(m, p)} next bytes {m.read(p + 0x14, 0x100).hex()[:16]}..", flush=True)
            return s
        import hashlib
        s0 = m.save()
        vc("first visit to Castle Grounds"); m.frame(60)
        goto(m, 16, 1, 6); m.frame(60)
        vc("VCUtM, death exit, VCUtM again")
        m.load(s0); goto(m, 6, 1, 0); m.frame(60); goto(m, 16, 1, 0); m.frame(60)
        vc("Castle, Castle Grounds, VCUtM")
        m.load(s0); goto(m, 6, 1, 0); m.frame(60); goto(m, 9); m.frame(60); goto(m, 6, 1, 0); m.frame(60); goto(m, 16, 1, 0); m.frame(60)
        vc("Castle, BoB, Castle, Castle Grounds, VCUtM")
        for n in ("castle_inside", "bob", "bbh", "bitfs", "castle_courtyard"):
            m.load(s0); goto(m, LV[n], 1, 0 if n == "castle_inside" else 0x0A if n != "castle_courtyard" else 0); m.frame(60)
            vc(f"NOT NATURAL: VCUtM straight from {n}")
    else:
        s0 = m.save()
        old = table(m)
        check(m, "castle_grounds", old)
        m.load(s0)
        old = goto(m, 6, 1, 0)
        s1 = m.save()
        check(m, "castle_inside", old)
        m.load(s1); m.frame(30); s1 = m.save()
        for n, lv in LV.items():
            if n in ("castle_inside", "castle_grounds"):
                continue
            m.load(s0 if n == "vcutm" else s1)
            try:
                old = goto(m, lv, 1, 0x0A if n not in ("castle_courtyard",) else 1)
                check(m, n, old)
            except RuntimeError as e:
                print(n, "FAILED", e, flush=True)
