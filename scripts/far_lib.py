"""H-0005 helpers: watch every note pan and every object's camera-space position while the game runs.

Read-only unless a caller writes memory itself. Struct offsets are for US and come from
external/sm64: include/types.h:122-134, include/object_fields.h, src/audio/internal.h:239-697, external.c:44-55.
"""
import collections
import math
import random
import struct

import numpy as np

from n64 import A, B, Z, START, CU, CD, CL, CR, R, L, N64, pad, sym, symbols
from tas import Tas

SET_PAN = sym("note_set_vel_pan_reverb")
OBJ, OBJ_SIZE, OBJ_N = sym("gObjectPool"), 0x260, 240
SFX = sym("gSequencePlayers") + 2 * 0x140        # SEQ_PLAYER_SFX
BANKS, CURSOUND = sym("sSoundBanks"), sym("sCurrentSound")
GLOBAL_SRC = sym("gGlobalSoundSource")
SEGTAB = sym("sSegmentTable") if "sSegmentTable" in symbols() else None

BHV = {a & 0xFFFFFF: n for n, a in symbols().items() if n.startswith("bhv") and a >> 24 == 0x13}


def bits(v):
    return struct.unpack(">f", struct.pack(">I", v & 0xFFFFFFFF))[0]


def random_inputs(seed, n):
    """Random but human-plausible input: a stick direction held 5 to 60 frames, buttons tapped."""
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        ang, mag = rnd.uniform(0, 2 * math.pi), rnd.choice([0, 40, 80, 80, 80, 80])
        x, y = int(mag * math.cos(ang)), int(mag * math.sin(ang))
        style = rnd.random()
        for i in range(rnd.randint(5, 60)):
            b = 0
            if style < 0.25 and i % 6 < 3:
                b |= A
            elif style < 0.35:
                b |= Z | (A if i % 4 == 0 else 0)      # long jumps
            elif style < 0.5 and i % 8 < 2:
                b |= B
            if rnd.random() < 0.02:
                b |= rnd.choice([CU, CD, CL, CR, R, L])
            if rnd.random() < 0.002:
                b |= START
            out.append(pad(b, x, y))
    return out[:n]


class Watch:
    """Attach to a console. Call scan() once per game frame; note pans are logged by a CPU breakpoint."""

    def __init__(self, m):
        self.m = m
        self.pans = collections.Counter()      # rounded pan of notes that use headset effects
        self.lo = {}                           # source -> (pan, vi) minimum
        self.hi = {}
        self.calls = self.hs_calls = 0
        self.bad = []                          # pans that would give a negative table index
        self.far = {}                          # behaviour -> (distance, x, z, vi, flags)
        self.pos = {}                          # behaviour -> largest |world coordinate|
        self.odd_ptr = collections.Counter()   # sound position pointers outside the object pool
        self.nan = []
        self.level = 0

    def attach(self):
        self.m.recompiler(cpu=False, rsp=True)
        self.m.on_cpu([SET_PAN], self.on_pan)

    def bhv(self, ptr):
        # segment 0x13 is loaded at a different address per level, so look it up every time
        v = self.m.u32(sym("sSegmentTable") + 4 * 0x13)
        off = ptr - (v & 0x1FFFFFFF | 0x80000000)
        return BHV.get(off, f"bhv+{off:x}" if 0 <= off < 0x10000 else hex(ptr))

    def source(self, layer):
        m = self.m
        if layer < 0x80000000 or layer >= 0x80800000:
            return "none"
        chan = m.u32(layer + 0x50)
        if chan < 0x80000000 or chan >= 0x80800000:
            return "layer without channel"
        sp = m.u32(chan + 0x40)
        if sp != SFX:
            return f"music seq {m.u8(sp + 5):02x}" if 0x80000000 <= sp < 0x80800000 else "no player"
        for b in range(10):
            if m.u32(SFX + 0x2C + 4 * b) == chan:
                i = m.u8(CURSOUND + b)
                if i == 0xFF:
                    return f"sfx bank {b} idle"
                s = BANKS + (b * 40 + i) * 0x1C
                x = m.u32(s)
                who = "global" if x == GLOBAL_SRC else hex(x)
                if OBJ <= x < OBJ + OBJ_N * OBJ_SIZE:
                    o = OBJ + (x - OBJ) // OBJ_SIZE * OBJ_SIZE
                    who = self.bhv(m.u32(o + 0x20C))
                return f"lvl {self.level} sfx {b}:{m.u32(s + 20) >> 16 & 0xFF:02x} {who}"
        return "sfx other channel"

    def on_pan(self, pc):
        m = self.m
        note = m.reg(4) & 0xFFFFFFFF
        p = bits(m.reg(6))
        self.calls += 1
        effect = m.u8(note) & 1
        self.hs_calls += effect
        layer = m.u32(note + 0x2C)
        if p != p:
            self.nan.append((m.vi, self.source(layer)))
            return
        self.pans[round(p, 2)] += 1
        src = self.source(layer) + ("" if effect else " (no headset effect)")
        if src not in self.lo or p < self.lo[src][0]:
            self.lo[src] = (p, m.vi)
        if src not in self.hi or p > self.hi[src][0]:
            self.hi[src] = (p, m.vi)
        if (p <= -0.1 or p >= 12.8) and len(self.bad) < 200:
            self.bad.append((m.vi, p, src))

    def scan(self):
        m = self.m
        self.level = m.s16(sym("gCurrLevelNum"))
        raw = np.frombuffer(m.read(OBJ, OBJ_N * OBJ_SIZE), dtype=">u4").reshape(OBJ_N, OBJ_SIZE // 4)
        active = (raw[:, 0x74 // 4] >> 16) & 1
        f = raw.astype(">u4").view(">f4")
        cam = f[:, 0x54 // 4:0x60 // 4].astype(np.float64)
        pos = f[:, 0xA0 // 4:0xAC // 4].astype(np.float64)
        with np.errstate(all="ignore"):
            dist = np.sqrt((cam ** 2).sum(axis=1))
        for i in np.nonzero(active | (dist > 30000) | np.isnan(dist))[0]:
            name = f"lvl {self.level} " + self.bhv(int(raw[i, 0x20C // 4])) + ("" if active[i] else " (freed slot)")
            d = float(dist[i])
            if name not in self.far or d > self.far[name][0] or d != d:
                self.far[name] = (d, float(cam[i, 0]), float(cam[i, 2]), m.vi)
            w = float(np.abs(pos[i]).max())
            if active[i] and w > self.pos.get(name, 0):
                self.pos[name] = w
        for b in range(10):                    # who is heard: any pointer that is not an object or the global source
            i = m.u8(CURSOUND + b)
            if i != 0xFF:
                x = m.u32(BANKS + (b * 40 + i) * 0x1C)
                if x != GLOBAL_SRC and not OBJ <= x < OBJ + OBJ_N * OBJ_SIZE:
                    self.odd_ptr[f"{x:#x} level {self.level} bank {b} status {m.u8(BANKS + (b * 40 + i) * 0x1C + 24)} vi {m.vi}"] += 1

    def report(self):
        top = sorted(self.far.items(), key=lambda kv: -kv[1][0])
        return {
            "calls": self.calls, "headset_effect_calls": self.hs_calls, "nan": self.nan[:20],
            "min_pan": min(((v[0], v[1], k) for k, v in self.lo.items()), default=None),
            "max_pan": max(((v[0], v[1], k) for k, v in self.hi.items()), default=None),
            "bad": self.bad, "odd_pointers": dict(self.odd_ptr),
            "lowest_by_source": sorted((v[0], v[1], k) for k, v in self.lo.items())[:40],
            "highest_by_source": sorted(((v[0], v[1], k) for k, v in self.hi.items()), reverse=True)[:40],
            "farthest_objects": top[:25],
            "largest_coordinates": sorted(self.pos.items(), key=lambda kv: -kv[1])[:25],
        }


def play(m, w, entries, limit_vi=10 ** 9, scan=True, on_frame=None):
    """Play input entries (one per controller poll) and scan once per game frame."""
    m.movie(entries)      # indexed by poll number since power-on, so this is always the whole input list
    last, stuck = -1, 0
    while m.polls < len(entries) and m.vi < limit_vi:
        m.frame()
        if m.polls != last:
            last, stuck = m.polls, 0
            if scan:
                w.scan()
            if on_frame:
                on_frame()
        else:
            stuck += 1
            if stuck > 900:
                return "stopped: no controller poll in 900 VIs"
    return "ok"


def summary(rep):
    lines = [f"calls {rep['calls']} with headset effect {rep['headset_effect_calls']} nan {len(rep['nan'])} "
             f"bad {len(rep['bad'])} odd pointers {rep['odd_pointers']}",
             f"min pan {rep['min_pan']}", f"max pan {rep['max_pan']}"]
    for k, v in rep["farthest_objects"][:6]:
        lines.append(f"  far {v[0]:9.1f}  x {v[1]:9.1f} z {v[2]:9.1f} vi {v[3]} {k}")
    for k, v in rep["largest_coordinates"][:3]:
        lines.append(f"  coord {v:9.1f} {k}")
    return "\n".join(lines)
