"""RESEARCH ONLY helpers (forced states, save states). Shared by the rsp_*.py scripts.

    c = Case("runs/castle_headset.json", wait=30)
    r = c.run(pan=-0.15, vis=6, hits=4, trace=True)
"""
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from n64 import N64, sym  # noqa: E402
from tas import Tas  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"


def fbits(v):
    return struct.unpack(">I", struct.pack(">f", v))[0]


def bitsf(v):
    return struct.unpack(">f", struct.pack(">I", v & 0xFFFFFFFF))[0]


def be32(b, o):
    return struct.unpack_from(">I", b, o)[0]


class Case:
    def __init__(self, movie, wait):
        self.m = m = N64()
        entries = Tas.load_movie(movie)
        m.movie(entries)
        while m.polls < len(entries):
            m.frame(10)
        m.frame(wait)
        self.state = m.save()

    def force(self, pan, hits, select=None, vel=None):
        """Install the CPU hook that replaces the pan argument. Returns the log of calls."""
        m, calls = self.m, []
        bits = None if pan is None else fbits(pan)

        def hook(pc):
            note = m.reg(4) & 0xFFFFFFFF
            old = bitsf(m.reg(6))
            sp = m.reg(29) & 0xFFFFFFFF
            n = sum(1 for c in calls if c["forced"])
            do = bits is not None and n < hits and (select is None or select(note, m))
            calls.append(dict(note=note, pan=old, vel=bitsf(m.reg(5)), forced=do, vi=m.vi, ra=m.reg(31) & 0xFFFFFFFF, sp=sp))
            if do:
                m.set_reg(6, bits)
                if vel is not None:
                    m.set_reg(5, fbits(vel))

        m.on_cpu([sym("note_set_vel_pan_reverb")], hook)
        return calls


def symbolize(addr):
    """Nearest US symbol at or below a KSEG0 or physical address."""
    import bisect
    from n64 import symbols
    global _TAB
    try:
        _TAB
    except NameError:
        items = sorted((v, k) for k, v in symbols().items() if 0x80000000 <= v < 0x80800000)
        _TAB = [v for v, _ in items], [k for _, k in items]
    a = (addr & 0xFFFFFF) | 0x80000000
    i = bisect.bisect_right(_TAB[0], a) - 1
    return "?" if i < 0 else f"{_TAB[1][i]}+0x{a - _TAB[0][i]:x}"
