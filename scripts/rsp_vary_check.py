"""RESEARCH ONLY (forced sound position, L2). For one replayed frame and several inputs, show the chain
picture -> DMEM -> dispatch -> write, so that a changed write can be tied to changed pixels.

    python scripts/rsp_vary_check.py <seed> <frame g> <x> <K> <name=btn,a,b> [...]
"""
import sys

import rsp_vk
from n64 import sym
from rsp_natural import Natural
from rsp_survey_moves import moves

seed, g, x, K = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
n = Natural(5, "other" if seed >= 100 else "all", moving=False)
m = n.m
mv, last = moves(seed), [m.polls]


def step(inp):
    m.pad(*inp)
    while m.polls == last[0]:
        m.frame()
    last[0] = m.polls


for _ in range(g - K):
    step(next(mv))
state = m.save()
for spec in sys.argv[5:]:
    name, v = spec.split("=")
    v = tuple(int(q, 0) for q in v.split(","))
    m.on_cpu([], None)
    m.load(state)
    m.recompiler(cpu=True, rsp=True)
    last[0] = m.polls
    for i in range(K + 1):
        step(v)
    m.recompiler(cpu=False, rsp=False)
    n.hooks(x, frames=4)
    m.pad(*v)
    m.dma_log(True)
    st = dict(on=False, n=0, row=None, lines=[])

    def rsp(pc, ins):
        if pc != 0x10C or st["n"] >= 6:
            return
        for e in m.dma_log(True):
            if not e[0] and e[4] == 255 and e[2] == 0x380 and 0x1CE000 <= e[1] < 0x1D8000:
                st["on"] = True
                st["row"] = e[1] + 255 * (e[3] + 8 + e[5])
                st["lines"].append(f"  list-end read {e[1]:06x}, last row {st['row']:06x}, pixels there {m.rdram(st['row'], 16).hex()}")
            if st["on"]:
                st["lines"].append(f"  dma {'W' if e[0] else 'R'} {e[1]:06x} dmem {e[2]:04x} len {e[3] + 8:x} rows {e[4] + 1} skip {e[5]:x} pc {e[6]:03x}")
        if st["on"]:
            st["n"] += 1
            w0, w1, tgt = m.rsp_reg(26) & 0xFFFFFFFF, m.rsp_reg(25) & 0xFFFFFFFF, m.rsp_reg(2) & 0xFFFFFFFF
            a = st["row"] + ((0x10 + 2 * (w0 >> 24 & 0x7F) - 0x380) & 0xFFF)
            st["lines"].append(f"  dispatch cmd {w0:08x} {w1:08x} target {tgt & 0xFFFF:04x}; first-row pixel for that slot {m.rdram(a & ~7, 8).hex()} at {a:06x}")

    m.on_rsp(rsp)
    for _ in range(4):
        m.frame()
        if st["n"] >= 6:
            break
    m.on_rsp(None)
    tail = [e for e in m.dma_log(True)][:6] if st["on"] else []
    print(name, v, "framebuffer1 row in picture: line", (((st["row"] or 0x3B5000) - 0x3B5000) // 640))
    print("\n".join(st["lines"][:24]))
    print("  then", [("W" if e[0] else "R", hex(e[1]), hex(e[2]), hex(e[3] + 8), e[4] + 1) for e in tail], flush=True)
    m.recompiler(cpu=True, rsp=True)
