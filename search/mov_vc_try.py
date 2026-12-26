"""H-0002, VCUtM: play plans from search/mov_vc_solve.py in the emulator. Input only; states are used for searching only.

    python search/mov_vc_try.py <plan index[,index...]> [extra frames] [punch] [save name]
Starts from movie poll 2206 (headset version). Every pan given to a note is read at a breakpoint.
punch = turn frame at the first far point on which B is pressed (his own voice), 0 for none.
"""
import json
import math
import struct
import sys
from mov_common import *
from mov_vc_base import load, SHIFT
from mov_vc_solve import s16f

GCAM = sym("gCamera")
FIRST = 2206


def stick_table():
    out = {}
    for x in range(-128, 128, 1):
        for y in range(-128, 128, 1):
            sx = 0 if abs(x) < 8 else x - 6 if x > 0 else x + 6
            sy = 0 if abs(y) < 8 else y - 6 if y > 0 else y + 6
            if sx * sx + sy * sy >= 60 * 60:
                a = round(math.atan2(sx, -sy) * 32768 / math.pi)
                out.setdefault(a // 4, (x, y))
    return out


TABLE = stick_table()


def aim(t, yaw):
    """Stick whose intended yaw (atan2s(-y, x) + camera yaw) is closest to yaw."""
    a = s16f(yaw - t.m.s16(t.m.u32(GCAM) + 2)) // 4
    for d in range(200):
        for q in (a + d, a - d):
            if q in TABLE:
                return TABLE[q]
    raise RuntimeError("no stick")


def mario_sounds(m):
    """Playing or waiting sounds of banks 0 to 2 whose position is Mario's: (bank, sound bits, status)."""
    o = m.u32(sym("gMarioObject")) + 0x54
    out = []
    for b in range(3):
        i = m.u8(sym("sCurrentSound") + b)
        if i != 0xFF:
            s = sym("sSoundBanks") + (b * 40 + i) * 0x1C
            if m.u32(s) == o:
                out.append(f"{m.u32(s + 20):08x}")
    return out


class Runner:
    def __init__(self, hook=True, first=FIRST):
        self.t, self.e = load(first)
        self.s = self.t.save()
        self.pans = []
        if hook:
            self.t.m.recompiler(cpu=False, rsp=True)
            self.t.m.on_cpu([sym("note_set_vel_pan_reverb")],
                            lambda pc: self.pans.append(struct.unpack(">f", struct.pack(">I", self.t.m.reg(6) & 0xFFFFFFFF))[0]))

    def poll(self): return len(self.t.log) - SHIFT

    def step(self, b=0, x=0, y=0, show=True):
        self.pans.clear()
        self.t.step(b, x, y)
        q = St(self.t)
        self.low = min(self.pans or [9])
        self.bad = [p for p in self.pans if p <= -0.1]
        self.q = q
        if show:
            print(f" {self.poll()} {b:04x} {x:4d} {y:4d} vi {q.vi} L{q.lev} {q.act:08x} ({q.pos[0]:.0f},{q.pos[1]:.0f},{q.pos[2]:.0f}) "
                  f"V {q.spd:.0f} yaw {q.yaw} c2o ({q.cam[0]:.0f},{q.cam[2]:.0f}) low {self.low:.3f} bad {len(self.bad)} "
                  f"{sorted({round(p, 2) for p in self.bad})[:3]} {mario_sounds(self.t.m)}", flush=True)
        return q

    def play_plan(self, pl, extra=6, punch=0, show=True):
        """k decays: 5 on the landing frames after the last long jump, the rest after the jump kick that puts Mario back
        on the rising platform (his height is only refreshed by a successful step, limit 78 units)."""
        t, e = self.t, self.e
        t.load(self.s)
        self.stopped = False
        p, k = pl["p"], pl["k"]
        late = min(k, 5)
        while self.poll() < p:
            n = self.poll() + 1
            v = e[n - 1 + SHIFT] if n <= 2236 else (Z | R | (A if n % 2 == 0 else 0)) << 16
            self.step(v >> 16, s8(v >> 8), s8(v), show and n > p - 1)
        for i in range(5):
            self.step(Z | R | A, 0, -80 if i < late else 0, show)   # A stays held so that B gives the kick
        self.step(R | A, *aim(t, pl["yaw1"]), show)   # one turn only: the kick must come within 7 frames of poll p
        self.step(R | A | B, 0, 0, show)
        for i in range(3):
            self.step(R, 0, -80 if i < k - late else 0, show)
        for tag, n, last in (("leg 1", len(pl["path1"]) + 1, pl["yaw1"]), ("leg 2", len(pl["path2"]) + 3, pl["yaw2"])):
            far = self.q.pos
            i = 0
            while i < n + (40 if punch else 0):
                b = R | B if tag == "leg 2" and punch and i == punch else R    # B at turn frame `punch`: his voice
                q = self.step(b, *aim(t, last), show)
                i += 1
                if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                    break
            else:
                return tag + " did not move him"
        if show:
            print("   planned x", pl["x"], "got", round(self.q.cam[0]))
        bad = len(self.bad)
        for i in range(extra):
            try:
                self.step(R | (B if i == 0 else 0), 0, 0, show)     # B in freefall: air kick, his voice starts here
            except RuntimeError:                                    # game stopped polling
                self.stopped = True
                break
            bad += len(self.bad)
        return bad

def s8(v):
    v &= 0xFF
    return v - 256 if v & 0x80 else v


if __name__ == "__main__":
    plans = json.loads((ROOT / "runs/mov_vc_plans.json").read_text())
    r = Runner()
    extra = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    punch = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    for i in sys.argv[1].split(","):
        pl = plans[int(i)]
        bad = r.play_plan(pl, extra, punch, len(sys.argv) > 5)
        print("plan", i, {k: pl[k] for k in ("p", "k", "yaw1", "yaw2", "x", "x3", "leg2_poll")}, "->", bad, "stopped", r.stopped, flush=True)
        if len(sys.argv) > 4 and isinstance(bad, int) and bad:
            r.t.save_movie(ROOT / f"runs/{sys.argv[4]}{i}.json", note="US 1 Key movie (rcombs) with headset menu, changed from "
                           "movie poll 2207 on for H-0002; input only", plan={k: v for k, v in pl.items() if k != "path1"})