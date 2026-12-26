"""S-12: draw the glitch picture (framebuffer 1) for any camera place, for the movement kinds of S-01 (old head). TOOLING ONLY: RAM writes and a save state (L2). Copy of scripts/sh_render.py (S-06) and xh_render.py (S-08).
    python scripts/rf_render.py test <kind number 0..3> <count> <seed> [poll of the drawn frame, before the derail: 3]     drawn pictures against the stored real plays"""
import glob, hashlib, json, random, struct, sys, time, zlib
import numpy as np
import fast_lib as L
from n64 import sym
LK, OBJ, OBJN = sym("gLakituState"), sym("gObjectPool"), 240 * 0x260
FBS = (0x38F800, 0x3B5000, 0x3DA800)
ROW0, ROW1 = 158, 200
KINDS = ["-4_2236_8_5960_-3410000.0", "-4_2236_-8184_2792_-2970000.0", "-4_2234_3752_12712_-2240000.0", "-4_2234_3752_12728_-2240000.0"]
f4 = np.float32


def pic(s):
    """name of a picture as in S-01: lines 158 to 195"""
    return hashlib.md5(s[:640 * 38]).hexdigest()[:8]


class Render:
    def __init__(self, w, tail, K):
        self.w, self.m = w, w.m
        m, e = w.m, w.inputs(tail) + [L.R] * 20
        st = w.tail_state(tail, K - L.HEAD - 6)
        m.load(st)
        self.stick = e[K]
        self.arr = (L.C.c_uint32 * 2000000)(*(e[:K] + [e[K]] * (2000000 - K)))
        m.d.n64_movie(self.arr, len(self.arr))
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
        m.w8(sym("gSoundMode"), 0)                          # no headset: no glitch while drawing

    def restore(self):
        m = self.m
        for a, v in self.snap:
            now = np.frombuffer(m.read(a, 4 * len(v)), ">u4")
            for i in np.nonzero(now != v)[0]:
                m.w32(a + 4 * int(i), int(v[i]))

    def frame(self, P):
        m = self.m
        self.restore()
        x = struct.unpack(">3I", P)
        for a in self.fix:
            for k in range(3):
                m.w32(a + 4 * k, x[k])
        k = (m.u16(sym("sRenderingFramebuffer")) + 2) % 3
        m.frame(2)
        return k

    def many(self, Ps, a=ROW0, b=ROW1):
        out = []
        for P in Ps:
            k = self.frame(P)
            self.m.frame(2)
            out.append(self.m.rdram(FBS[k] + 640 * a, 640 * (b - a)))
        return out


def quick(r, Ps, a=ROW0, b=ROW1):
    """as Render.many, one game frame per picture instead of two: the picture is complete in buffer (k + 2) % 3 after its own frame. 23 of 30 pictures equal to many()"""
    out = []
    for P in Ps:
        k = r.frame(P)
        out.append(r.m.rdram(FBS[(k + 2) % 3] + 640 * a, 640 * (b - a)))
    return out


def rows(kind):
    r = {}
    for g in sorted(glob.glob("runs/fast/pics.*.jsonl")):
        for l in open(g):
            if f'"fam": "{KINDS[kind]}"' in l and l.endswith("\n"):
                q = json.loads(l); r.setdefault(q["pic"], q)
    return list(r.values())


def place(w, q):
    """camera place of a stored play at the frame before the derail"""
    n = len(q["tail"])
    w.plain.load(w.tail_state(q["tail"], n - 10))
    return w.plain.read(LK + 0x0C, 12)


if __name__ == "__main__":
    kind, cnt, rng = int(sys.argv[2]), int(sys.argv[3]), random.Random(int(sys.argv[4]))
    R = rows(kind); rng.shuffle(R)
    w = L.World()
    P = [place(w, q) for q in R[:cnt]]
    t = R[cnt]["tail"]
    d = None
    w.m.load(w.tail_state(t, len(t) - 14)); w.m.movie(w.inputs(t) + [L.R] * 300); w.m.dma_log(True)
    while not any(x[4] for x in w.m.dma_log(True)): w.m.frame()
    d = w.m.polls; print("kind", KINDS[kind], "derail at poll", d, "tail end", L.HEAD + len(t), flush=True)
    for back in ([int(sys.argv[5])] if len(sys.argv) > 5 else (2, 3, 4, 5)):
        try:
            r = Render(w, t, d - back)
            own = pic(r.many([r.P0] * 2)[1])
            t0 = time.time(); S = r.many(P); dt = (time.time() - t0) / len(P)
            print("back", back, "template", R[cnt]["pic"], own, "same", sum(pic(s) == q["pic"] for s, q in zip(S, R)), "of", cnt, "different", len({pic(s) for s in S}), "s per picture", round(dt, 4), flush=True)
        except Exception as x:
            print("back", back, "failed", repr(x)[:200], flush=True)


