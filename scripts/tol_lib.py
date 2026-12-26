"""RESEARCH ONLY (forced RDRAM writes, L2). Shared code for the junk-write tests of N-01.

A trial = load a save state of the US 1 Key movie (headset menu in front, no derail), write bytes to RDRAM only (uncached address, as an RSP DMA
does), let the movie go on, and compare what happens with the same state without a write.
"""
import json
import pathlib
import random
import zlib

import m64lib
from n64 import N64, ROOT, sym

LV, AREA, F, M, T, CR, SAVE = (sym(s) for s in ("gCurrLevelNum", "gCurrAreaIndex", "gCurrSaveFileNum", "gMarioStates", "gGlobalTimer", "gCurrCreditsEntry",
                                                "gSaveBuffer"))
CMD = 0x8038BE28  # sCurrentCmd, static, from research/payload-analysis.md
# start states: name -> (movie poll after the 59 poll shift, VIs to watch). Levels 18, 16 and 6 (basement).
STATES = {"vcutm": (2255, 640), "moat": (2445, 400), "base": (2600, 400)}


def rows():
    """Real picture rows (lines 158 to 195) from the natural derails: random 16-bit pixels runs for picture-like junk."""
    out = []
    for f in sorted((ROOT / "runs").glob("rsp_vc_farm.jsonl.*")):
        for line in open(f):
            out.append(zlib.decompress(bytes.fromhex(json.loads(line)["pic"])))
    return out


class Lab:
    def __init__(self, names=("vcutm",)):
        self.m, self.e, self.s, self.ctl = N64(), m64lib.headset(), {}, {}
        self.m.movie(self.e)
        for n in sorted(names, key=lambda k: STATES[k][0]):
            while self.m.polls < STATES[n][0]:
                self.m.frame()
            self.s[n] = self.m.save()
        for n in names:
            self.ctl[n] = self.trial(n, [])

    def trial(self, name, writes, vis=None, detail=False, later=None):
        """writes: [(physical address, bytes)]. Returns a dict with 'tags' (progress), 'dead' and the level path."""
        m = self.m
        m.load(self.s[name])
        m.movie(self.e)
        for a, b in writes:
            assert a % 4 == 0 and len(b) % 4 == 0
            for i in range(0, len(b), 4):
                m.w32(0xA0000000 | a + i, int.from_bytes(b[i:i + 4], "big"))
        path, last, frozen, tags, act = [], None, 0, set(), []
        for v in range(0, vis or STATES[name][1], 4):
            m.frame(4)
            t = m.u32(T)
            frozen = frozen + 4 if t == last else 0
            last = t
            k = (m.s16(LV), m.s16(AREA))
            if not path or path[-1] != k:
                path.append(k)
            a = m.u32(M + 12)
            if not act or act[-1] != a:
                act.append(a)
            if m.s16(F) == 4:
                tags.add("STAGE_SELECT")
            if 0x8032D7CC <= m.u32(CR) < 0x8032D93C:
                tags.add("CREDITS")
            if a in (0x1909, 0x1918, 0x131A, 0x1917):
                tags.add(f"ACT{a:x}")
            if frozen >= 60 or "STAGE_SELECT" in tags or "CREDITS" in tags:
                break
        dead = frozen >= 60
        f = m.s16(F)
        fl = stars = None
        if 1 <= f <= 4:
            b = m.read(SAVE + 0x70 * (f - 1), 0x38)
        else:
            a = SAVE + 0x70 * (f - 1)
            b = m.read(a, 0x38) if 0x80000000 <= a < 0x80400000 - 0x38 and a % 4 == 0 else bytes(0x38)
        fl = int.from_bytes(b[8:12], "big")
        stars = sum(bin(c & 0x7F).count("1") for c in b[12:12 + 15]) + bin(fl >> 24 & 0x7F).count("1")
        if "STAGE_SELECT" not in tags:
            tags |= {n for n, bit in (("KEY1", 0x50), ("KEY2", 0xA0)) if fl & bit}
            tags |= {f"STARS{n}" for n in (8, 30, 50, 70) if stars >= n}
        r = dict(tags=sorted(tags), dead=dead, path=path, stars=stars, flags=f"{fl:08x}", file=f, v=v, act=[f"{q:x}" for q in act[-3:]], n=len(act))
        c = self.ctl.get(name)
        if c:
            extra = [p for p in path if p not in c["path"]]
            r["newlevels"] = extra
            if any(1 < p[0] < 40 for p in extra):
                r["tags"].append("NEWLEVEL")
        return r
