"""N-06: make movement plans with camera variants. TOOLING: the stick is aimed again for each camera, with a save state of an input-only run; the result
is only an input list, which is then played from power-on by pair_run.py. Movement code follows verify/novel_axes.py and scripts/tol_farm.py.
"""
import hashlib
import pathlib
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
import rsp_vk  # noqa: F401,E402
import m64lib  # noqa: E402
import mov_vc_farm as F  # noqa: E402
from mov_vc_try import aim  # noqa: E402
from n64 import A, B, Z  # noqa: E402
from tas import Tas  # noqa: E402

R = 0x00100000


class Gen(F.Farm):
    def __init__(self):
        self.t, self.e, self.pans = Tas(), m64lib.headset(), []
        for v in self.e[:F.BASE + F.SHIFT]:
            self.t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
        self.s = self.t.save()

    def prefix(self, pl, r0, cam=None):
        """Everything before the first turn. Needs only p, signs, early and late of the plan. Returns a state for branch()."""
        t = self.t
        self.cam = cam or {}
        t.load(self.s)
        self.start = len(t.log)
        js, p, go = F.jumps(pl["p"]), pl["p"], self.go
        early, signs = set(pl["early"]), {int(k): v for k, v in pl["signs"].items()}
        for q in range(F.BASE + 1, p + 1):
            r = F.R if q >= r0 else 0
            if q in js:
                sg = signs.get(q, 0)
                go(Z | A | r, *(aim(t, F.s16f(F.YAW0 + (0 if sg > 0 else 0x8000))) if sg else (0, 0)))
            else:
                go(Z | r, 0, -80 if q in early else 0)
        for i in range(5):
            go(Z | F.R | A, 0, -80 if i < pl["late"] else 0)

    def go(self, b, x=0, y=0):
        return self.step(b | self.cam.get(self.poll() + 1, 0), x, y, False)

    def branch(self, pl, kick):
        """The turns and the two far moves. Returns the tail or None."""
        t, go = self.t, self.go
        go(F.R | A, *aim(t, pl["yaw1"]))
        go(F.R | A | B)
        for i in range(3):
            go(F.R, 0, -80 if i < pl["late"] - 5 else 0)
        for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 3, pl["yaw2"])):
            far = self.q.pos
            for _ in range(n):
                q = go(F.R, *aim(t, yaw))
                if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                    break
            else:
                return None
        self.lak = self.q.lpos
        return [f"{v:08x}" for v in t.log[self.start:] + [R | (B << 16 if i == kick else 0) for i in range(8)]]

    def play(self, pl, r0, kick, cam=None):
        """cam: {movie poll: C buttons}. Returns the tail or None."""
        self.prefix(pl, r0, cam)
        return self.branch(pl, kick)

    def finish(self, tail):
        """Go on from where play() stopped to the first odd DMA: (list end, md5 of picture lines 158-195, writes, strip). Search tool: comes from a state."""
        m, e = self.t.m, self.e[:F.BASE + F.SHIFT] + [int(v, 16) for v in tail]
        m.movie(e + [R] * 400)
        m.dma_log(True)
        while m.polls < len(e) + 6:
            pre = m.rdram(0x3B5000 + 640 * 158, 640 * 38)
            m.frame()
            log = m.dma_log(True)
            odd = [x for x in log if x[4]]
            if odd:
                x = odd[0]
                k = x[7]
                return (x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0), hashlib.md5(pre).hexdigest()[:8], [(y[1], y[3] + 8, y[4]) for y in log[log.index(x):] if y[0] and y[7] == k], pre
        return None
