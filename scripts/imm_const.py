"""Offline. Handler pixels that load microcode from low RDRAM or the depth buffer (0x?010-0x?03b): what does each program do?

    python scripts/imm_const.py <out.txt> <cap> [cap ...]        cap = name_n of runs/imm_caps
The handler pixel is forced, everything else (row, registers, RDRAM, depth buffer) is a natural input-only derail with real pictures.
"""
import collections
import pathlib
import sys

from imm_brute import CAPS, state
from imm_low import dis
from rsp_sim import Sim

f = open(sys.argv[1], "w")
tally = collections.Counter()
for cap in sys.argv[2:]:
    s0, r = state(cap, pathlib.Path(sys.argv[1]).with_suffix(".state"))
    ram = (CAPS / f"{cap}.ram").read_bytes()
    for hi in range(8):
        for t in range(0x010, 0x03C, 4):
            v = hi << 12 | t
            s = Sim(ram, bytes(s0.im), r, 20000)
            s.d[:] = s0.d
            a = 0x10 + r[1]
            s.d[a & 0xFFF], s.d[a + 1 & 0xFFF] = v >> 8, v & 0xFF
            s.r[2] = v
            s.sp, s.dr = 0x380, 0
            trace, pc, left, vec = collections.Counter(), t, 40000, 0
            first = []
            while left > 0:
                n0 = len(s.dma)
                why = s.run(pc)
                left -= why[2] + 1
                if why[0] == "VEC":
                    vec, pc = vec + 1, why[1] + 4 & 0xFFC
                    continue
                break
            imem = [x for x in s.dma if x[0] == "R" and x[2] & 0x1000]
            w = [x for x in s.dma if x[0] == "W"]
            src = imem[0][1] if imem else None
            tally[hi, why[0], len(w) > 0] += 1
            code = [int.from_bytes(ram[src + 4 * i:src + 4 * i + 4], "big") for i in range(0x3E0)] if src is not None else []
            kinds = collections.Counter(dis(c).split()[0] for c in code)
            print(f"{cap} pixel {v:04x} source {src if src is None else hex(src)} stop {why[0]} {why[1]:03x} vec {vec} imem loads {len(imem)} "
                  f"{[hex(x[1]) for x in imem[1:4]]} other reads {[(hex(x[1]), hex(x[2]), x[3], x[4]) for x in s.dma if x not in imem and x[0] == 'R'][:3]} "
                  f"writes {[(hex(x[1]), hex(x[2]), x[3], x[4]) for x in w[:3]]} rdp {sum(x[0] == 'RDP' for x in s.dma)} code {kinds.most_common(7)}", file=f)
print(sorted(tally.items()))
