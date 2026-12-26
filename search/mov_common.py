"""Shared helpers for the movement agent (H-0002). Searching uses save states; movies are always full input lists.

    base(name) -> Tas at the end of runs/<name>.json, using a cached save state when there is one.
"""
import pathlib
import pickle
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from n64 import *  # noqa
from tas import Tas, MARIO  # noqa

CACHE = ROOT / "runs/mov_cache"
BK2 = ROOT / "external/movies/7161S/bk2/Input Log.txt"
NAMES = ["AU", "AD", "AL", "AR", "dU", "dD", "dL", "dR", "St", "Z", "B", "A", "CU", "CD", "CR", "CL", "L", "R"]
BITS = {"dU": DU, "dD": DD, "dL": DL, "dR": DR, "St": START, "Z": Z, "B": B, "A": A,
        "CU": CU, "CD": CD, "CR": CR, "CL": CL, "L": L, "R": R}


def play(t, entries):
    for v in entries:
        x = (v >> 8 & 0xFF)
        y = v & 0xFF
        t.step(v >> 16, x, y)


def base(name):
    """Tas positioned at the end of runs/<name>.json. The cached state is a search convenience only."""
    CACHE.mkdir(exist_ok=True)
    f = CACHE / (name + ".pkl")
    t = Tas()
    if f.exists():
        (state, log) = pickle.loads(f.read_bytes())
        t.m.load(state)
        t.log = log
    else:
        play(t, Tas.load_movie(ROOT / f"runs/{name}.json"))
        f.write_bytes(pickle.dumps((t.m.save(), t.log)))
    return t


def tas_inputs():
    """Published JP movie as (buttons, x, y) per video frame. Guide only."""
    out = []
    for line in open(BK2, encoding="utf-8"):
        m = re.match(r"\|..\|\s*(-?\d+),\s*(-?\d+),(.{18})\|", line)
        if m:
            b = 0
            for n, c in zip(NAMES, m[3]):
                if c != "." and n in BITS:
                    b |= BITS[n]
            out.append((b, int(m[1]), int(m[2])))
    return out


class St:
    """Snapshot of Mario and camera values."""
    def __init__(self, t):
        m = t.m
        self.f = len(t.log)
        self.vi = m.vi
        self.act = t.action
        self.pos = t.pos
        self.spd = t.speed
        self.yaw = m.s16(MARIO + 0x2E)
        self.vy = m.f32(MARIO + 0x4C)
        self.intyaw = m.s16(MARIO + 0x24)
        self.floorh = m.f32(MARIO + 0x70)
        mo = m.u32(MARIO + 0x88)
        self.cam = tuple(m.f32(mo + 0x54 + 4 * i) for i in range(3)) if mo else None
        lk = sym("gLakituState")
        self.lpos = tuple(m.f32(lk + 0x8C + 4 * i) for i in range(3))
        self.lev = t.level

    def __str__(self):
        c = self.cam or (0, 0, 0)
        return (f"f{self.f} vi{self.vi} L{self.lev} {self.act:08x} p({self.pos[0]:.1f},{self.pos[1]:.1f},{self.pos[2]:.1f})"
                f" spd{self.spd:.2f} vy{self.vy:.1f} yaw{self.yaw} iy{self.intyaw} fl{self.floorh:.0f}"
                f" c2o({c[0]:.0f},{c[1]:.0f},{c[2]:.0f}) lk({self.lpos[0]:.0f},{self.lpos[1]:.0f},{self.lpos[2]:.0f})")
