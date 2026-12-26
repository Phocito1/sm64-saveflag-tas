"""Which IMEM word, reached as the handler of the first picture command, starts which DMA? Uses the scalar simulator rsp_sim.py
with vector instructions skipped (they touch only vector registers and DMEM), so results are a map, not proof.

    python scripts/big_entries.py            table of all 1024 entries, grouped
State: registers of a traced silent derail (runs/rsp_silent_regs.json); DMEM after the long read is filled with a marker picture.
"""
import collections
import re

from rsp_lib import RUNS, ROOT
from rsp_sim import Sim, load_snap

snap = load_snap(RUNS / "rsp_silent_regs.json")
names = {}
for line in open(ROOT / "external/sm64/build/us/rsp/audio.bin.sym"):
    m = re.match(r"([0-9A-Fa-f]{8}) (\S+)", line)
    if m and not m[2].startswith("."):
        names[int(m[1], 16) & 0xFFF] = m[2]


class Skip(Sim):
    """Vector instructions become no-ops."""
    def __init__(self, *a):
        super().__init__(*a)
        for i in range(0, 4096, 4):
            op = self.im[i] >> 2
            if op in (18, 0x32, 0x3A):
                self.im[i:i + 4] = bytes(4)


def entry(pc, end=0x1D1FC8, w0=0x12131415, w1=0x03040506, hi=0x4000):
    """Registers as they are at `jr $2` for the first picture command."""
    s = Skip(bytes(0x400000), snap["imem"], snap["regs"], 4000)
    for i in range(0, 4096, 2):  # marker picture: halfword = 0x8000 | dmem address | 1
        s.d[i:i + 2] = (0x8000 | i | 1).to_bytes(2, "big")
    for i in range(0x320, 0x360, 4):
        s.d[i:i + 4] = (0x00100000 + i).to_bytes(4, "big")
    s.d[0x380:0x388] = w0.to_bytes(4, "big") + w1.to_bytes(4, "big")
    r = s.r
    # list-end read: $1 = 0x380, $2 = end, $3 = -1, $30 = 0
    r[28], r[27], r[29], r[30] = end + 8, 0xFFFFFFF8, 0x388, 0xFFFFFFF8
    r[26], r[25] = w0, w1
    r[1] = w0 >> 23 & 0xFE
    h = hi | pc
    r[2] = h if h < 0x8000 else h | 0xFFFF0000
    r[3] = 0xFFFFFFFF
    why = s.run(pc)
    return s, why


if __name__ == "__main__":
    print("registers at the snapshot", {i: hex(v) for i, v in enumerate(snap["regs"]) if v})
    print("handlers", {hex(k): v for k, v in sorted(names.items()) if not v.startswith("@@")})
    out = collections.OrderedDict()
    for pc in range(0, 0x1000, 4):
        s, why = entry(pc)
        d = [(x[0], hex(x[1]), hex(x[2]), hex(x[3]), x[4] + 1, hex(x[5])) for x in s.dma[:2]]
        big = [i for i, x in enumerate(s.dma) if x[0] == "W" and x[4] >= 15]
        k = (tuple(d), why[0], len(s.dma) > 2, bool(big))
        out.setdefault(k, []).append(pc)
    tot = 0
    for (d, why, more, big), pcs in out.items():
        if big:
            tot += len(pcs)
        if d or why != "BREAK":
            rng = f"{pcs[0]:03x}" + (f"..{pcs[-1]:03x} ({len(pcs)})" if len(pcs) > 1 else "")
            print(f"{rng:16s} {why:6s}{' BIG WRITE' if big else ''}{' more' if more else ''} {d}")
    print("entries that lead to a write of 16 or more rows:", tot, "of 1024 words")
