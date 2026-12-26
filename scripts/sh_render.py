"""S-06: draw the glitch picture for any camera place without playing the way there. TOOLING ONLY: RAM writes and a save state (L2). A picture found here counts only after a real input plays it.
With R held (camera Fixed) the camera stands still at P, so the picture of the derail (framebuffer 1, drawn in the frame of poll 2292) depends on P only: 3 floats.
One template run is stopped before that frame. For each P: put Mario, camera and objects back, write P, run one game frame, read the framebuffer one frame later.
    python scripts/sh_render.py test <count>        compares with pictures of real plays from runs/sh/pics.*.jsonl"""
import json
import random
import struct
import sys
import time
import numpy as np
import sh_lib as H
from sh_lib import L, D, HEAD, R
from n64 import sym
LK = sym("gLakituState")
FBS = (0x38F800, 0x3B5000, 0x3DA800)
OBJ, OBJN = sym("gObjectPool"), 240 * 0x260


class Render:
    def __init__(self, w, tail, k=2291):
        self.w, m = w, w.m
        self.m = m
        n, e = len(tail), w.inputs(tail)
        st = w.tail_state(tail, n - 12)
        m.load(st)
        m.movie(e[:2291] + [e[k]] * 2000000)
        while m.polls < 2291:
            m.frame()
        m.frame()                                           # the second VI of that game frame: the game waits now
        cam = m.u32(sym("gCamera"))
        self.ranges = [(sym("gMarioStates"), 0xC8), (0x8033C520, 0x240), (sym("sStatusFlags") & ~3, 8), (cam, 0x70), (OBJ, OBJN)]
        # 0x8033C520 to 0x8033C760: gPlayerCameraState .. gLakituState; the rest of the camera variables follow
        self.ranges.append((0x8033C760, 0x100))
        self.snap = [(a, np.frombuffer(m.read(a, k), ">u4").copy()) for a, k in self.ranges]
        self.P0 = m.read(LK + 0x0C, 12)
        self.fix = []
        for a, v in self.snap:
            if a == OBJ:
                continue
            b, i = v.tobytes(), 0
            while (i := b.find(self.P0, i)) >= 0:
                if i % 4 == 0:
                    self.fix.append(a + i)
                i += 4
        m.w8(sym("gSoundMode"), 0) if hasattr(m, "w8") else None
        self.input = m
        self.writes = 0

    def restore(self):
        m = self.m
        for a, v in self.snap:
            now = np.frombuffer(m.read(a, 4 * len(v)), ">u4")
            for i in np.nonzero(now != v)[0]:
                m.w32(a + 4 * int(i), int(v[i]))
                self.writes += 1

    def frame(self, P):
        """Compute and start drawing the frame with the camera at P (12 bytes). -> framebuffer it goes to"""
        m = self.m
        self.restore()
        x = struct.unpack(">3I", P)
        for a in self.fix:
            for k in range(3):
                m.w32(a + 4 * k, x[k])
        k = (m.u16(sym("sRenderingFramebuffer")) + 2) % 3
        m.frame(2)
        return k

    def many(self, Ps, a=H.ROW0, b=H.ROW1):
        """Yield the strips (lines a to b) for a list of camera places."""
        out = []
        for P in Ps:
            k = self.frame(P)
            self.m.frame(2)                                 # one more game frame, else the picture shows the frame before (tested)
            out.append(self.m.rdram(FBS[k] + 640 * a, 640 * (b - a)))
        return out

f4 = np.float32


class Quick(Render):
    """Same picture in half the time: write the camera as the game would leave it after its own update, then only the drawing is left (one game frame)."""
    def __init__(self, w, tail, k=2291):
        super().__init__(w, tail, k)
        m = self.m
        self.stick = w.inputs(tail)[k]
        self.tab = np.frombuffer(m.read(0x80386000, 0x5000), ">f4").astype(f4), np.frombuffer(m.read(0x8038B000, 0x802), ">u2").astype(int)
        self.frame(self.P0)
        self.snap = [(a, np.frombuffer(m.read(a, 4 * len(v)), ">u4").copy()) for a, v in self.snap]
        self.foc = tuple(f4(m.f32(LK + 4 * i)) for i in range(3))      # curFocus, the same for every camera place

    def atan(self, y, x):
        t = lambda a, b: int(self.tab[1][int(f4(f4(f4(a / b) * f4(1024)) + f4(.5)))]) if b else int(self.tab[1][0])
        if x >= 0:
            if y >= 0:
                r = t(x, y) if y >= x else 0x4000 - t(y, x)
            else:
                y = -y
                r = 0x4000 + t(y, x) if y < x else 0x8000 - t(x, y)
        else:
            x = -x
            if y < 0:
                y = -y
                r = 0x8000 + t(x, y) if y >= x else 0xC000 - t(y, x)
            else:
                r = 0xC000 + t(y, x) if y < x else -t(x, y)
        return r & 0xFFFF

    def focus(self, P):
        """clamp_pitch of camera.c: focus rounded to the angles of the game"""
        d = [f4(a - b) for a, b in zip(self.foc, P)]
        h = f4(np.sqrt(f4(f4(d[0] * d[0]) + f4(d[2] * d[2]))))
        dist = f4(np.sqrt(f4(f4(f4(d[0] * d[0]) + f4(d[1] * d[1])) + f4(d[2] * d[2]))))
        pitch, yaw = self.atan(h, d[1]), self.atan(d[2], d[0])
        s, c = (lambda a: self.tab[0][a >> 4]), (lambda a: self.tab[0][(a >> 4) + 1024])
        dc = f4(dist * c(pitch))
        return f4(P[0] + f4(dc * s(yaw))), f4(P[1] + f4(dist * s(pitch))), f4(P[2] + f4(dc * c(yaw))), yaw

    def many(self, Ps, a=H.ROW0, b=H.ROW1):
        out, m = [], self.m
        for P in Ps:
            x = [f4(v) for v in struct.unpack(">3f", P)]
            F = self.focus(x)
            self.restore()
            for i, v in enumerate(struct.unpack(">3I", P)):
                m.w32(LK + 0x8C + 4 * i, v)
                m.w32(LK + 0x0C + 4 * i, v)
                m.w32(LK + 0x80 + 4 * i, struct.unpack(">I", struct.pack(">f", F[i]))[0])
            k = (m.u16(sym("sRenderingFramebuffer")) + 1) % 3
            m.frame(2)
            out.append(m.rdram(FBS[k] + 640 * a, 640 * (b - a)))
        return out


if __name__ == "__main__" and sys.argv[1] == "quick":
    import glob
    import hashlib
    rows = [json.loads(l) for g in glob.glob(str(D / "pics.3?.jsonl")) for l in open(g) if l.endswith("\n")]
    random.Random(5).shuffle(rows)
    rows = [q for q in rows if q["pic"] != "3596a469"][:41]
    w = H.World("none")
    Ps = []
    for q in rows[1:]:
        w.plain.load(w.tail_state(q["tail"], len(q["tail"]) - 12))
        Ps.append(w.plain.read(LK + 0x0C, 12))
    r = Render(w, rows[0]["tail"])
    A = r.many(Ps)
    r = Quick(w, rows[0]["tail"])
    t = time.time()
    B = r.many(Ps)
    print("seconds per picture", (time.time() - t) / len(Ps))
    A2 = [(int((np.frombuffer(x, ">u2") != np.frombuffer(y, ">u2")).sum()), r.focus([f4(v) for v in struct.unpack(">3f", P)])[3]) for x, y, P in zip(A, B, Ps)]
    print("pixels that differ between the slow and the quick way, yaw", A2)
    sys.exit()

if __name__ == "__main__":
    import glob
    import hashlib
    rows = [json.loads(l) for g in glob.glob(str(D / "pics.3?.jsonl")) for l in open(g) if l.endswith("\n")]
    random.Random(4).shuffle(rows)
    rows = [q for q in rows if q["pic"] != "3596a469"][:int(sys.argv[2]) + 1]
    w, Ps = H.World("none"), []
    for q in rows[1:]:
        st = w.tail_state(q["tail"], len(q["tail"]) - 12)
        Ps.append(w.plain.read(LK + 0x0C, 12))
    r = Render(w, rows[0]["tail"], int(sys.argv[3]) if len(sys.argv) > 3 else 2291)
    s = r.many([r.P0] * 4)
    print("template", rows[0]["pic"], [hashlib.md5(x).hexdigest()[:8] for x in s], "Mario", r.m.f32(sym("gMarioStates") + 0x3C))
    print("places of P", [hex(a) for a in r.fix], "vi", r.m.vi, "poll", r.m.polls)
    r.many(Ps[:3])
    t, r.writes = time.time(), 0
    S = r.many(Ps)
    dt = time.time() - t
    ok = 0
    for q, s, P in zip(rows[1:], S, Ps):
        h = hashlib.md5(s).hexdigest()[:8]
        ok += h == q["pic"]
        print(q["pic"], h, [round(v, 2) for v in struct.unpack(">3f", P)], "yaw2", q["plan"]["yaw2"], flush=True)
    print("same", ok, "of", len(S), "seconds per picture", dt / (len(S) + 1), "words written per frame", r.writes / (len(S) + 1), "poll", r.m.polls)
