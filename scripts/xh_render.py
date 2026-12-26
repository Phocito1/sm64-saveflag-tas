"""S-08: draw the glitch picture (framebuffer 1, drawn in the frame of poll 2301) for any camera place. TOOLING ONLY: RAM writes and save states (L2). Copy of the idea of sh_render.py (S-06) for the S-07 setup.
    python scripts/xh_render.py test <count> <seed>      real plays against the drawn picture"""
import json, random, struct, sys, time, hashlib
import numpy as np
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, sym
import sh_render as SR
LK, FBS, OBJ, OBJN = SR.LK, SR.FBS, SR.OBJ, SR.OBJN
K = 2300


class Render(SR.Render):
    def __init__(self, w, tail):
        self.w, self.m = w, w.m
        m = w.m
        e = w.inputs(tail)
        st = w.tail_state(tail, K - HEAD - 6)
        m.load(st)
        m.movie(e[:K] + [e[K]] * 2000000)
        while m.polls < K:
            m.frame()
        m.frame()
        cam = m.u32(sym("gCamera"))
        self.ranges = [(sym("gMarioStates"), 0xC8), (0x8033C520, 0x240), (sym("sStatusFlags") & ~3, 8), (cam, 0x70), (OBJ, OBJN), (0x8033C760, 0x100)]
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
        m.w8(sym("gSoundMode"), 0)                          # no headset: the far step must not start the glitch here
        self.stick, self.input, self.writes = e[K], m, 0

    def many(self, Ps, a=H.ROW0, b=H.ROW1):
        return SR.Render.many(self, Ps, a, b)


class Quick(Render):
    atan, focus, many = SR.Quick.atan, SR.Quick.focus, SR.Quick.many

    def __init__(self, w, tail):
        super().__init__(w, tail)
        m, f4 = self.m, np.float32
        self.tab = np.frombuffer(m.read(0x80386000, 0x5000), ">f4").astype(f4), np.frombuffer(m.read(0x8038B000, 0x802), ">u2").astype(int)
        self.frame(self.P0)
        self.snap = [(a, np.frombuffer(m.read(a, 4 * len(v)), ">u4").copy()) for a, v in self.snap]
        self.foc = tuple(f4(m.f32(LK + 4 * i)) for i in range(3))


if __name__ == "__main__" and sys.argv[1] == "test":
    n, rng, w, P = int(sys.argv[2]), random.Random(int(sys.argv[3])), H.World(), H.plans()
    pl, rows, late = P[0], [], sys.argv[4] if len(sys.argv) > 4 else "none"
    while len(rows) < n + 1:
        r0 = rng.randint(HEAD + 3, 2298)
        press = H.presses(rng, HEAD + 2, r0 - 1, rng.randint(0, 8), (4, 2, 1, 1, 2))
        if late != "none" and rows:
            press.update(H.presses(rng, r0, 2300, 3, dict(down=(4,), side=(1, 2), up=(8,))[late]))
        w.head()
        t = w.tail(pl if not rows else rng.choice(P), r0, press, HEAD + 1)
        if not t:
            continue
        mid = w.tail_state(t, 40)
        a = w.play(mid, t, cap=1)
        w.plain.load(w.tail_state(t, K - HEAD))
        w.plain.frame()
        q = w.plain.read(LK + 0x0C, 12)
        if a is None:                                    # the game stops without a long read: the picture is there all the same
            m = w.m
            m.load(mid); m.movie(w.inputs(t) + [H.R] * 300)
            while m.vi < 4994:
                m.frame()
            fb = m.rdram(L.FB1, L.FBN)
        else:
            fb = a["fb"]
        rows.append((t, q, fb[640 * H.ROW0:640 * H.ROW1], a and a["end"]))
    f4 = np.float32
    d = lambda x, y: int((np.frombuffer(x[640 * 4:640 * 16], ">u2") != np.frombuffer(y[640 * 4:640 * 16], ">u2")).sum())
    for C in (Render, Quick):
        r = C(w, rows[0][0])
        t = time.time()
        S = r.many([q for _, q, _, _ in rows[1:]])
        print(C.__name__, "s per picture", round((time.time() - t) / n, 3), "pixels that differ, of 3840:", [d(s, x[2]) for s, x in zip(S, rows[1:])], flush=True)
    print("distinct", len({x[2][640 * 4:640 * 16] for x in rows[1:]}), "template self", d(r.many([r.P0])[0], rows[0][2]), [H.pic(bytes(640 * H.ROW0) + x[2] + bytes(L.FBN)) for x in rows])
    print([tuple(round(v) for v in struct.unpack(">3f", x[1])) for x in rows])



class Fast(Render):
    """Same pictures, one game frame each: the picture of one camera place is finished while the next one is computed."""
    def __init__(self, w, tail):
        super().__init__(w, tail)
        ch = {}
        for _ in range(6):                                  # which words does a frame change?
            self.frame(self.P0)
            for a, v in self.snap:
                now = np.frombuffer(self.m.read(a, 4 * len(v)), ">u4")
                ch.setdefault(a, set()).update(np.nonzero(now != v)[0].tolist())
        old = {a: v for a, v in self.snap}
        self.words = [(a + 4 * i, int(old[a][i])) for a, s in ch.items() for i in sorted(s)]
        self.n = 0

    def restore(self):
        if not hasattr(self, "words"):
            return super().restore()
        w32 = self.m.d.n64_w32
        for a, v in self.words:
            w32(a, v)

    def many(self, Ps, a=H.ROW0, b=H.ROW1):
        out, last = [], None
        for P in list(Ps) + [self.P0]:
            k = self.frame(P)
            if last is not None:
                out.append(self.m.rdram(FBS[last] + 640 * a, 640 * (b - a)))
            last = k
        return out


if __name__ == "__main__" and sys.argv[1] == "fast":
    from xh_dbg0 import img
    w, rng = H.Exit(), random.Random(3)
    t = None
    while not t:
        x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284)
        t = x and w.finish(x["dec"], {}, 2284, 2260)
    Ps = []
    while len(Ps) < 80:
        cam = H.presses(rng, HEAD + 2, 2286, rng.randint(0, 9), (4, 2, 1, 1, 2))
        w.head()
        for q in range(HEAD + 1, 2289):
            if q > HEAD + 11 and rng.random() < .3:
                Ps.append(w.plain.read(LK + 0x0C, 12))
            w.go(q, cam.get(q, 0))
    R = []
    for C in (Render, Fast):
        r = C(w, t)
        r.many([r.P0] * 2)
        t0 = time.time()
        R.append(r.many(Ps))
        print(C.__name__, (time.time() - t0) / len(Ps), "words", len(getattr(r, "words", [])))
    print("pictures that differ", sum(a != b for a, b in zip(*R)), "of", len(Ps))
    ix = {}
    for i, a in enumerate(R[0]):
        ix.setdefault(a, i)
    print([ix.get(b) for b in R[1]][:40])
    px = lambda x, y: int((np.frombuffer(x, ">u2") != np.frombuffer(y, ">u2")).sum())
    print([px(a, b) for a, b in zip(*R)][:30])
