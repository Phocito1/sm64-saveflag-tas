"""N-07 route builder. Closed-loop play with an open-loop input log, one u32 per controller poll, always counted from power-on.

Research only (L2): save states while building, and one forced 0x20-byte junk write over the save flags of file A at the derail.
The finished input list is checked by route_demo.py from power-on without any state.
"""
import json
import math
import pathlib
import pickle
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n64  # noqa: E402
n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"      # real pictures
import m64lib  # noqa: E402
from n64 import A, B, CD, CL, CR, CU, N64, R, START, Z, pad, sym  # noqa: E402,F401
from rsp_vk import png  # noqa: E402

RUN = n64.ROOT / "runs/route"
RUN.mkdir(exist_ok=True)
M = sym("gMarioStates")
LV, AR, T = sym("gCurrLevelNum"), sym("gCurrAreaIndex"), sym("gGlobalTimer")
SAVE = 0x80207700
RNG = 0x8038EEE0


def survivor(k):
    tov = lambda x: int(x, 16) if isinstance(x, str) else x
    lines = (n64.ROOT / "runs/rsp_vc_survivors.jsonl").read_text().splitlines()
    return m64lib.headset()[:2249] + [tov(v) for v in json.loads(lines[k])["tail"]]


def stars(b, start=0x207700):
    """What the game counts after the junk b (0x20 bytes) lands at physical address start on an empty file."""
    f = bytearray(0x38)
    f[0x08 + 3] |= 1
    for i, v in enumerate(b):
        o = start + i - 0x207700
        if 0 <= o < 0x38:
            f[o] = v
    flags = int.from_bytes(f[8:12], "big")
    n = sum(bin(f[12 + i] & 0x7F).count("1") for i in range(25)) + bin(flags >> 24 & 0x7F).count("1")
    return flags, n


class Dead(Exception):
    pass


class Play:
    def __init__(self):
        self.m = N64()
        self.log = []

    # one controller poll at a time
    def step(self, b=0, x=0, y=0):
        m = self.m
        p = m.polls
        v = pad(b, int(x), int(y))
        m.d.n64_pad(v)
        for _ in range(300):
            m.frame()
            if m.polls != p:
                self.log += [v] * (m.polls - p)
                return self
        raise Dead(f"no poll for 300 VIs, {self.info()}")

    def play(self, entries):
        for v in entries:
            self.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)

    def save(self):
        return self.m.save(), len(self.log), self.log[:]

    def load(self, s):
        self.m.load(s[0])
        self.log = s[2][:]

    def dump(self, name):
        with open(RUN / (name + ".state"), "wb") as f:
            pickle.dump(self.save(), f)

    def undump(self, name):
        with open(RUN / (name + ".state"), "rb") as f:
            self.load(pickle.load(f))
        return self

    # game variables
    lvl = property(lambda s: s.m.s16(LV))
    area = property(lambda s: s.m.s16(AR))
    act = property(lambda s: s.m.u32(M + 0x0C))
    x = property(lambda s: s.m.f32(M + 0x3C))
    y = property(lambda s: s.m.f32(M + 0x40))
    z = property(lambda s: s.m.f32(M + 0x44))
    vy = property(lambda s: s.m.f32(M + 0x4C))
    v = property(lambda s: s.m.f32(M + 0x54))
    yaw = property(lambda s: s.m.s16(M + 0x2E))
    floor = property(lambda s: s.m.f32(M + 0x70))
    hp = property(lambda s: s.m.s16(M + 0xAE))
    rng = property(lambda s: s.m.u16(RNG))

    @property
    def camyaw(self):
        area = self.m.u32(M + 0x90)
        cam = self.m.u32(area + 0x24)
        return self.m.s16(cam + 2) if cam >> 31 else 0

    def info(self):
        return (f"vi {self.m.vi} poll {self.m.polls} L{self.lvl}.{self.area} act {self.act:08x} pos ({self.x:.0f},{self.y:.0f},{self.z:.0f}) "
                f"v {self.v:.1f} vy {self.vy:.1f} yaw {self.yaw & 0xffff:04x} floor {self.floor:.0f} cam {self.camyaw & 0xffff:04x} hp {self.hp:04x}")

    def stick(self, yaw, mag=80):
        """Stick values that point Mario to a world yaw (s16 units)."""
        a = (yaw - self.camyaw) * math.pi / 32768
        return round(mag * math.sin(a)), round(-mag * math.cos(a))

    def aim(self, x, z):
        return round(math.atan2(x - self.x, z - self.z) * 32768 / math.pi)

    def dist(self, x, z):
        return math.hypot(x - self.x, z - self.z)

    def go(self, x, z, near=80, limit=300, btn=None, stop=None, mag=80):
        """Run to a point. btn(self, i) gives buttons. Returns True when near or when stop() is true."""
        for i in range(limit):
            if (stop and stop(self)) or self.dist(x, z) < near:
                return True
            self.step(btn(self, i) if btn else 0, *self.stick(self.aim(x, z), mag))
        return False

    def shot(self, name):
        w, h, raw = self.m.image()
        rgb = bytearray()
        for i in range(0, len(raw), 4):
            rgb += bytes((raw[i + 2], raw[i + 1], raw[i]))
        png(RUN / (name + ".png"), w, h, bytes(rgb))


def cs16(v):
    return ((v + 0x8000) & 0xFFFF) - 0x8000


def find_junk(drained, start=0x207700, need=70):
    """First seed whose 0x20 random bytes have key 2, the wanted moat bit and at least `need` stars."""
    for seed in range(100000):
        b = random.Random(seed).randbytes(32)
        f, n = stars(b, start)
        if f & 0xA0 and bool(f & 0x200) == drained and n >= need:
            return seed, b


# ---- movement helpers ----
WALK, IDLE, LJ, LJ_LAND = 0x04000440, 0x0C400201, 0x03000888, 0x00000479
BREAST, SWIM_END = 0x300024D0, 0x300024D1


def swim(p, x, z, y=None, near=200, limit=900, stop=None):
    """Swim to a point. A full stroke, then A again on frame 7 of the glide (mario_actions_submerged.c, act_swimming_end)."""
    last = 0
    for i in range(limit):
        if (stop and stop(p)) or p.dist(x, z) < near or not p.act & 0x2000:
            return True
        err = cs16(p.aim(x, z) - p.yaw)
        yv = p.m.s16(M + 0x34)
        want = max(-700, min(700, err // 6))
        sx = -max(-80, min(80, want // 9))
        sx = 0 if abs(sx) < 4 else (sx + 6 if sx > 0 else sx - 6)
        sy = 0
        if y is not None:
            pitch = math.atan2(y - p.y, max(200, p.dist(x, z))) * 32768 / math.pi
            sy = -max(-80, min(80, round(pitch / 252)))
            sy = 0 if abs(sy) < 2 else max(-59, min(86, sy + (6 if sy > 0 else -6)))
        t = p.m.u16(M + 0x1A)
        a = p.act
        btn = 0
        if a == SWIM_END:
            btn = A if t >= 7 else 0
        elif a not in (BREAST, 0x300024D2):
            btn = A if not last else 0
        last = btn
        p.step(btn, max(-86, min(86, sx)), sy)
    return False


def run(p, pts, jump=True, near=120, limit=600, stop=None, slow=None, lj_min=700):
    """Run through way points, with long jumps on straight parts longer than lj_min."""
    for j, q in enumerate(pts):
        x, z = q[0], q[-1]
        for i in range(limit):
            if stop and stop(p):
                return True
            d = p.dist(x, z)
            if d < near or (near < d < 350 and j + 1 < len(pts) and abs(cs16(p.aim(x, z) - p.yaw)) > 0x4000):
                break
            want = p.aim(x, z)
            off = abs(cs16(want - p.yaw))
            a, b = p.act, 0
            if jump and off < 0x800:
                if a == WALK and p.v > 28 and d > lj_min:
                    b = Z
                elif a == 0x04808459 and p.v > 15:      # crouch slide
                    b = Z | A
                elif a == LJ_LAND and d > lj_min - 100:
                    b = Z | (A if p.m.u16(M + 0x1A) >= 1 else 0)
                elif a == LJ:
                    b = Z
            p.step(b, *p.stick(want))
        else:
            return False
    return True


def mash(p, cond, limit=1500, b=A, per=4):
    """Tap a button (every per polls) until cond(p)."""
    for i in range(limit):
        if cond(p):
            return True
        p.step(b if i % per == 0 else 0)
    return False

def hop(p, x, z, y, limit=80, near=130, hold=12):
    """Jump up to a higher step whose middle is (x, z) and floor height y. A held for a full jump."""
    air = 0
    for i in range(limit):
        grounded = not p.act & 0x800
        if grounded and abs(p.y - y) < 30:
            return True
        if grounded:
            air = 0
            b = 0 if p.log and p.log[-1] >> 16 & A else A
        else:
            air += 1
            b = A if air < hold else 0
        p.step(b, *p.stick(p.aim(x, z)))
    return False