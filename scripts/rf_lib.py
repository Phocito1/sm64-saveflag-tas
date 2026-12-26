"""S-12: shared tools. Settings: rr, ri, ir, ii (as in S-09) and ii8 = both interpreters + audio length register in steps of 8 bytes (knob a=2 of the review core).
Consoles: `plain` = external/n64headless_rf (no pictures, knobs), `draw` = external/n64headless_xr (real pictures, knobs). SEARCH ONLY where states are used (L2). Data in runs/rf."""
import collections, ctypes, hashlib, json, pathlib, pickle, sys, time, zlib
import n64
from n64 import sym, CD, CL, CR, CU
import rsp_vk  # noqa: F401
import m64lib
import fast_lib as L
ROOT = n64.ROOT
D = ROOT / "runs/rf"
D.mkdir(exist_ok=True)
import os
R, T = 0x00100000, sym("gGlobalTimer")
HTAG = os.environ.get("RF_HEAD", "2.6")                              # seed.number of a menu head (rf_heads.py), or old = the head of S-01 and S-09
if HTAG == "old":
    HEAD, H0 = 2249, m64lib.headset()[:2249]
else:
    import importlib
    HEAD, H0 = 2243, []                                             # movie poll 2190; filled below (rf_heads imports this module)
PLAIN, DRAW = ROOT / "external/n64headless_rf/libn64.dll", ROOT / "external/n64headless_xr/libn64.dll"
SETS = dict(rr=(1, 1, 0), ri=(1, 0, 0), ir=(0, 1, 0), ii=(0, 0, 0), ii8=(0, 0, 2), ii1=(0, 0, 1), rr8=(1, 1, 2), rr1=(1, 1, 1))
FAM = "-4_2236_8_5960_-3410000.0"


def console(setting="ii8", draw=False, knobs=(), dll=None):
    """One console per copy of the library in a process: a second console of the same kind needs its own dll file."""
    c, r, a = SETS[setting]
    n64.DLL = pathlib.Path(dll) if dll else DRAW if draw else PLAIN
    m = n64.N64(recompiler=bool(c and r))
    if c != r:
        m.recompiler(c, r)
    m.setting, m.draw = setting, draw
    m.d.n64_rob_count.restype = ctypes.c_uint32
    m.d.n64_rob_time.restype = ctypes.c_uint64
    for k, v in (("a", a),) + tuple(knobs):
        m.d.n64_rob_knob(ctypes.c_int({"j": 0, "p": 1, "s": 2, "a": 3}[k]), ctypes.c_longlong(int(v)))
    m.d.n64_rob_log(0)
    return m


def tail(e):
    return [int(v, 16) if isinstance(v, str) else v for v in e]


class World:
    """Search from a base state (poll 2248 of an input-only run in the same setting)."""
    def __init__(self, setting="ii8", draw=True, knobs=()):
        self.setting, self.want, self._m, self.n = setting, draw, None, collections.Counter()
        self.knobs = tuple(knobs)
        self.p = console(setting, False, knobs)
        f = D / (f"base_{HTAG}_" + setting + "".join(f"_{k}{v}" for k, v in knobs) + ".z")
        if not f.exists():
            self.p.movie(H0 + [R] * 100)
            while self.p.polls < HEAD - 1:
                self.p.frame()
            f.write_bytes(zlib.compress(pickle.dumps(self.p.save()), 1))
        self.p.frame()
        self.base = pickle.loads(zlib.decompress(f.read_bytes()))

    @property
    def m(self):
        if self._m is None:
            self._m = console(self.setting, True, self.knobs)
            self._m.frame()
        return self._m

    def load(self, m, st):
        m.load(st)
        if m.draw:
            m.d.n64_rob_reset()

    def inputs(self, t):
        return H0 + tail(t)

    def to(self, m, st, e, k):
        self.load(m, st)
        m.movie(e + [R] * 400)
        v = m.vi
        while m.polls < HEAD + k:
            m.frame()
            if m.vi > v + 4 * (k + 10) + 60:
                return False
        return True

    def end(self, ln, frames=16):
        """On to the first long DMA -> (list end, snapshot of the start of that frame) or None"""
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

    def sound(self, st, t, frames=60):
        """List end and snapshot of input t from state st"""
        self.load(self.p, st)
        self.p.movie(self.inputs(t) + [R] * 400)
        while self.p.polls < HEAD + len(t) - 12:
            self.p.frame()
        return self.end(len(t), frames)

    def play(self, t, st=None, cap=60, long=0):
        """Real pictures from a state. Same as ac_lib.IW.play"""
        m = self.m
        self.load(m, st or self.base)
        e = self.inputs(t)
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
            t2 = m.u32(T)
            if t2 != last:
                last, since = t2, m.vi
            if m.vi - since >= max(8, long) or m.vi - vi0 >= cap + long:
                break
        now = m.rdram(0x207700, 0x30)
        fl, s = L.stars(now)
        return dict(end=first, vi=vi0, pic=hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8], fb=fb, wr=wr[:12], odd=odd[:6], tasks=len(bad), save=now.hex(), changed=now != save, flags=f"{fl:08x}", stars=s, alive=m.vi - since < 8, vi2=m.vi)


def fast(fl, s):
    """Flags that allow the short route of v3: door or key 2, moat drained, under 50 stars"""
    return bool(fl & 0xA0 and fl & 0x200 and s < 50)


def sound_id(E, a):
    """(list end, state key, note hash) of World.end"""
    if not a or not a[0]:
        return None
    i, k = E.add(a[1])
    if i < 0:
        return hex(a[0]), None, None
    h = E.ev.info(i)[1]
    E.d.fe_drop(i)
    return hex(a[0]), k, h[:6]


if HTAG != "old":
    import rf_menu
    H0 = rf_menu.make(*map(int, HTAG.split(".")))[:HEAD]
