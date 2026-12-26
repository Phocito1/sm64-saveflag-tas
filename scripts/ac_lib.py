"""S-09: shared tools for the build with BOTH INTERPRETERS (ii). SEARCH ONLY where states are used (L2); but in this setting a state continues exactly like the run without a state (scripts/ac_state.py, runs/ac/fid.txt).
Everything is kept in runs/ac."""
import collections
import json
import pathlib
import pickle
import time
import zlib
import n64
n64.N64.__init__.__defaults__ = n64.N64.__init__.__defaults__[:-1] + (False,)          # recompiler=False for every console of this process
import rsp_vk  # noqa: F401,E402
import m64lib  # noqa: E402
import fast_lib as L  # noqa: E402
from n64 import N64, sym, CD, CL, CR, CU  # noqa: E402
ROOT = n64.ROOT
D = ROOT / "runs/ac"
HEAD, R, T = 2249, 0x00100000, sym("gGlobalTimer")
DLLS = dict(plain=ROOT / "external/n64headless/libn64.dll", vk=ROOT / "external/n64headless_vk/libn64.dll", rob=ROOT / "external/n64headless_rob/libn64.dll")
H0 = m64lib.headset()[:HEAD]


def console(kind):
    n64.DLL = DLLS[kind]
    m = N64(recompiler=False)
    m.kind = kind
    return m


class IW:
    """plain = sounds only (no pictures), draw = the build with pictures (only made when needed)"""
    def __init__(self, base="base_ii.z"):
        self.p, self._m = console("plain"), None
        f = D / base
        if not f.exists():
            self.p.movie(H0 + [R] * 100)
            while self.p.polls < HEAD - 1:
                self.p.frame()
            f.write_bytes(zlib.compress(pickle.dumps(self.p.save()), 1))
        self.p.frame()
        self.base = pickle.loads(zlib.decompress(f.read_bytes()))
        self.n = collections.Counter()

    @property
    def m(self):
        if self._m is None:
            self._m = console("rob")
            self._m.d.n64_rob_log(0)
            self._m.frame()
        return self._m

    def load(self, m, st):
        m.load(st)
        if m.kind == "rob":
            m.d.n64_rob_reset()

    def inputs(self, tail):
        return H0 + [int(v, 16) if isinstance(v, str) else v for v in tail]

    def to(self, m, st, e, k):
        """From state st with input e until tail index k is the next poll. False = the game stopped."""
        self.load(m, st)
        m.movie(e + [R] * 400)
        v = m.vi
        while m.polls < HEAD + k:
            m.frame()
            if m.vi > v + 4 * (k + 10) + 60:
                return False
        return True

    def end(self, ln, frames=16):
        """The plain console stands near the end: on to the first long DMA -> (list end, snapshot of the start of that frame) or None"""
        p = self.p
        p.dma_log(True)
        for _ in range(frames):
            pre = (p.rdram(), p.rsp_mem(), p.read(p.u32(sym("gAudioTask")), 0x50))
            p.frame()
            for x in p.dma_log(True):
                if x[4]:
                    return (x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0), pre
            if p.polls > HEAD + ln + 3:
                break
        return None

    def play(self, tail, st=None, cap=60, long=0):
        """Real pictures from the base state (or st). Like fast_lib.World.play."""
        import hashlib
        m = self.m
        self.load(m, st or self.base)
        e = self.inputs(tail)
        m.movie(e + [R] * 6000)
        while m.polls < len(e) - 14:
            m.frame()
        m.dma_log(True)
        save, first, bad, odd, wr, fb, last, since, vi0 = m.rdram(0x207700, 0x30), None, {}, [], [], b"", None, None, 0
        for _ in range(500 + cap + long):
            if first is None:
                fb = m.rdram(L.FB1, L.FBN)
            m.frame()
            for x in m.dma_log(True):
                if x[4] and x[7] not in bad:
                    bad[x[7]] = len(bad)
                    if first is None:
                        first, since, vi0, last = (x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0), m.vi, m.vi, m.u32(T)
                    odd.append([x[1], x[2], x[3] + 8, x[4], m.vi - vi0])
                if x[0] and x[7] in bad and (not 0x1C1000 <= x[1] < 0x201000 or x[1] + ((x[3] + 8 + x[5]) * x[4]) + x[3] >= 0x207000) and len(wr) < 40:
                    wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
            if first is None:
                if m.polls > len(e) + 6:
                    return None
                continue
            t = m.u32(T)
            if t != last:
                last, since = t, m.vi
            if m.vi - since >= max(8, long) or m.vi - vi0 >= cap + long:
                break
        now = m.rdram(0x207700, 0x30)
        return dict(end=first, vi=vi0, pic=hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8], fb=fb, wr=wr[:12], odd=odd[:6], tasks=len(bad), save=now.hex(), changed=now != save, alive=m.vi - since < 8, vi2=m.vi)


def tree(w, tail, lo, hi, leaf, secs=1e9, most=10**9, cd=CD, gap=2, rng=None, keep=1.0):
    """All late C-down patterns in tail[lo..hi] (never two polls in a row), walked with states so that shared beginnings are played once. leaf(pattern, tail, (list end, snapshot) or None) -> True to stop."""
    t0, p, n = time.time(), w.p, [0]
    ln, base = len(tail), [int(v, 16) for v in tail]
    if not w.to(p, w.base, w.inputs(tail), lo):
        return None

    def walk(st, k, t, pat, here):
        if n[0] >= most or time.time() - t0 > secs:
            return True
        for press in ((0, 1) if rng is None or rng.random() < .5 else (1, 0)):
            if press and pat and pat[-1] > k - gap:
                continue
            if rng is not None and keep < 1 and rng.random() > keep:
                continue
            t2 = list(t)
            if press:
                t2[k] |= cd << 16
            if not here:
                w.load(p, st)
            here = False
            p.movie(H0 + t2 + [R] * 400)
            if k == hi:                                    # the first long DMA can come in the next frame: no step without watching (the first version missed it and saw the SECOND task)
                n[0] += 1
                if leaf(pat + [k] * press, t2, w.end(ln)):
                    return True
                continue
            v = p.vi
            p.dma_log(True)
            while p.polls < HEAD + k + 1 and p.vi < v + 12:
                p.frame()
            if p.polls < HEAD + k + 1 or any(x[4] for x in p.dma_log(True)):
                w.n["early or stopped"] += 1
                continue
            if walk(p.save(), k + 1, t2, pat + [k] * press, True):
                return True
        return False

    # a leaf right after the last step needs no state; inner nodes go back to theirs
    return walk(p.save(), lo, base, [], True), n[0]

