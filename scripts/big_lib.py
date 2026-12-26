"""RESEARCH ONLY (save states, poked framebuffer pixels: L2 at best). Force the picture command of a natural silent derail.

The trigger itself is the input-only movie runs/mov_trig_idx1.json (or a tail of runs/rsp_vc_in_*.jsonl). What is forced is the content
of the 0x1000-byte framebuffer 1 row that the list-end read leaves in DMEM.

    b = Big()                       # vk build, runs to one VI before the derail, saves a state
    r = b.go(image=bytes|None, handler=0x825D, w1=0x0024AEE8, vis=60)
"""
import json
import struct
import time

import rsp_vk  # noqa: F401
from n64 import N64, ROOT, sym, symbols
from rsp_lib import RUNS, symbolize  # noqa: F401
from tas import Tas

SHIFT, R_HELD, FB1 = 59, 0x00100000, 0x3B5000
TIMER, MARIO = sym("gGlobalTimer"), sym("gMarioStates")
WARP, CRED, CURCMD = 0x8033B250, sym("gCurrCreditsEntry"), 0x8038BE28
THREADS = {"idle": sym("gIdleThread"), "main": sym("gMainThread"), "audio": sym("gSoundThread"), "game": sym("gGameLoopThread")}


def near(a):
    s = symbolize(a)
    return s


def entries(src, line=0):
    if str(src).endswith(".json"):
        return Tas.load_movie(src)
    import m64lib
    h = json.loads(open(src).read().splitlines()[line])
    return m64lib.headset()[:h.get("first", 2190) + SHIFT] + [int(v, 16) for v in h["tail"]]


class Big:
    def __init__(self, src=RUNS / "mov_trig_idx1.json", line=0, start=2246, verbose=True):
        m = self.m = N64()
        t = time.time()
        m.movie(entries(src, line) + [R_HELD] * 4000)
        while m.polls < start + SHIFT:
            m.frame()
        self.states = {m.vi: m.save()}
        m.dma_log(True)
        self.end = None
        for _ in range(60):
            keep = m.save()
            self.pre = m.rdram()
            m.frame()
            log = m.dma_log(True)
            hit = [e for e in log if not e[0] and e[4] == 255 and e[2] == 0x380]
            if hit:
                self.end, self.state, self.vi = hit[0][1], keep, keep[0]
                self.natural = log
                break
        assert self.end, "no list-end read"
        self.row = self.end + 0x1FD808
        self.picture = bytearray(0x1000)      # natural DMEM image after the long read
        for a in range(0x1000):
            self.picture[a] = self.pre[self.row + ((a - 0x380) & 0xFFF)]
        if verbose:
            print(f"ready in {time.time() - t:.0f}s vi {self.vi} list end {self.end:06x} row {self.row:06x} line {(self.row - FB1) / 640:.2f} "
                  f"cmd {self.picture[0x380:0x388].hex()}", flush=True)

    def image(self, base=None, handler=None, w0=None, w1=None, out=None, count=None, seg=None):
        d = bytearray(self.picture if base is None else base)
        if w0 is not None:
            d[0x380:0x384] = w0.to_bytes(4, "big")
        if w1 is not None:
            d[0x384:0x388] = w1.to_bytes(4, "big")
        if handler is not None:
            a = 0x10 + (d[0x380] & 0x7F) * 2
            d[a:a + 2] = handler.to_bytes(2, "big")
        if out is not None:
            d[0x362:0x364] = out.to_bytes(2, "big")
        if count is not None:
            d[0x364:0x366] = count.to_bytes(2, "big")
        if seg is not None:
            a = 0x320 + 4 * d[0x384]
            d[a:a + 4] = seg.to_bytes(4, "big")
        return d

    def poke(self, d):
        for a in range(0, 0x1000, 4):
            if d[a:a + 4] != self.picture[a:a + 4]:
                self.m.w32(0xA0000000 | (self.row + ((a - 0x380) & 0xFFF)), int.from_bytes(d[a:a + 4], "big"))

    def look(self):
        m = self.m
        return dict(gt=m.u32(TIMER), lvl=m.s16(sym("gCurrLevelNum")), act=f"{m.u32(MARIO + 12):08x}", op=f"{m.u16(WARP + 2):x}",
                    dt=m.s16(WARP + 4), cred=f"{m.u32(CRED):08x}", mode=m.s16(sym("sCurrPlayMode")), cmd=f"{m.u32(CURCMD):08x}")

    def threads(self):
        m, o = self.m, {}
        for n, t in THREADS.items():
            pc = m.u32(t + 0x11C)
            o[n] = (m.u16(t + 0x10), f"{pc:08x}", near(pc) if 0x80000000 <= pc < 0x80400000 else "?", f"cause {m.u32(t + 0x120):x}")
        f = m.u32(sym("__osFaultedThread"))
        o["faulted"] = f"{f:08x}"
        pc = m.reg(32) & 0xFFFFFFFF
        o["cpu"] = (f"{pc:08x}", near(pc) if 0x80000000 <= pc < 0x80400000 else "?")
        return o

    def go(self, d=None, vis=60, stop_frozen=40, after=None):
        """Load, poke, run. Returns (stray writes of the derail VI and the next, timeline summary)."""
        m = self.m
        m.load(self.state)
        if d is not None:
            self.poke(d)
        m.dma_log(True)
        g0 = m.u32(TIMER)
        writes, last, frozen, n = [], None, 0, 0
        for n in range(vis):
            m.frame()
            if n < 3:
                writes += [e for e in m.dma_log(n < 2) if e[0] and not 0x1C1000 <= e[1] < 0x246000]
            if after:
                after(n)
            g = m.u32(TIMER)
            frozen, last = (frozen + 1 if g == last else 0), g
            if frozen >= stop_frozen:
                break
        r = self.look()
        r.update(ran=r["gt"] - g0, frozen=frozen, vis=n + 1)
        return writes, r


def ended(r):
    return r["cred"] != "00000000" or r["lvl"] == 25 or r["op"] in ("17", "15")
