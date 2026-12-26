"""RESEARCH ONLY (forced writes, save states; L2 at best). Helpers for the payload experiments.

raw64(m, addr, value): writes 8 bytes straight to RDRAM through the uncached KSEG1 alias (0xA0000000). host.cpp
n64_w32 -> CPU::writeDebug -> bus.write when the access is uncached, so the CPU data cache is not touched. That is what
an RSP DMA write does. m.w32() on a 0x80... address changes the cache line instead when the line is resident.
"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from n64 import N64, ROOT, sym  # noqa: E402
from tas import Tas  # noqa: E402

M = sym("gMarioStates")
STATES = ROOT / "runs/pay_states"


def raw32(m, a, v):
    m.w32((a & 0x1FFFFFFF) | 0xA0000000, v)


def raw64(m, a, v):
    assert a % 8 == 0
    raw32(m, a, v >> 32)
    raw32(m, a + 4, v & 0xFFFFFFFF)


def rawbytes(m, a, data):
    assert a % 8 == 0 and len(data) % 8 == 0
    for i in range(0, len(data), 4):
        raw32(m, a + i, int.from_bytes(data[i:i + 4], "big"))


def rd(m, a, n):
    """RSP view."""
    return m.rdram(a & 0x7FFFFF, n)


def resident(m, a):
    """True if the D-cache line of a (cached address) is resident. Leaves RDRAM as it was."""
    a &= ~3
    old = int.from_bytes(rd(m, a, 4), "big")
    v = m.u32(a)
    probe = v ^ 0x5A5A5A5A
    raw32(m, a, probe)
    r = m.u32(a) != probe
    raw32(m, a, old)
    return r


def castle(movie="castle_headset", extra=0, **kw):
    """Console right after the movie's last poll plus `extra` VIs with a neutral pad."""
    m = N64(**kw)
    entries = Tas.load_movie(ROOT / f"runs/{movie}.json")
    m.movie(entries)
    while m.polls < len(entries):
        m.frame()
    m.frame(extra)
    return m


def obs(m):
    s = lambda n: m.s16(sym(n))
    return dict(vi=m.vi, gt=m.u32(sym("gGlobalTimer")), lvl=s("gCurrLevelNum"), area=s("gCurrAreaIndex"),
                act=f"{m.u32(M + 0xC):08x}", st=m.u16(M + 0x18), tm=m.u16(M + 0x1A), arg=m.u32(M + 0x1C),
                cred=f"{m.u32(sym('gCurrCreditsEntry')):08x}", mode=s("sCurrPlayMode"),
                op=f"{m.u16(sym('sDelayedWarpOp')):x}", dt=s("sDelayedWarpTimer"),
                wd=m.read(sym("sWarpDest"), 8).hex())


def trace(m, vis, step=1, key=("lvl", "act", "arg", "cred", "mode", "wd"), show=print, stop=None):
    """Run and print every change of the key fields. Reports a stalled game timer once."""
    last, prev_gt, stall = None, None, 0
    events = []
    for _ in range(0, vis, step):
        m.frame(step)
        o = obs(m)
        k = tuple(o[x] for x in key)
        if k != last:
            events.append(o)
            if show:
                show(o)
            last = k
        stall = stall + step if o["gt"] == prev_gt else 0
        prev_gt = o["gt"]
        if stall >= 240:
            events.append(dict(o, HANG=True, pc=f"{m.reg(32) & 0xFFFFFFFF:08x}"))
            if show:
                show("HANG: gGlobalTimer stopped", o, events[-1]["pc"])
            break
        if stop and stop(o):
            break
    return events


class Timer:
    def __enter__(self): self.t = time.time(); return self
    def __exit__(self, *a): print(f"[{time.time() - self.t:.1f}s]", flush=True)
