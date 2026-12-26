"""RESEARCH ONLY (forced sound position, L2). Take a hit of rsp_search.py, replay it, then change only the controller input of the
last K game frames and see whether the address or data that the derailed RSP writes changes.

    python scripts/rsp_vary.py <seed> <frame g> <x> <K> <out.json>
"""
import json
import sys

import rsp_vk  # noqa: F401
from n64 import A, B, Z, CD, CL, CR, CU, R, sym
from rsp_lib import symbolize
from rsp_natural import Natural
from rsp_search import VIS, analyse
from rsp_survey_moves import moves

seed, g, x, K, out = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
VARIANTS = [("original", None)] + [(f"stick {a},{b}", (0, a, b)) for a, b in
                                   [(0, 0), (0, 80), (0, 79), (0, 60), (0, 40), (0, -80), (80, 0), (79, 0), (60, 0), (-80, 0), (-60, 0),
                                    (56, 56), (57, 56), (-56, 56), (56, -56), (-56, -56), (30, 70), (-30, 70)]]
VARIANTS += [(n, (b, 0, 0)) for n, b in [("A", A), ("B", B), ("Z", Z), ("C-left", CL), ("C-right", CR), ("C-up", CU), ("C-down", CD), ("R", R)]]


def main():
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
    orig = [next(mv) for _ in range(K + 1)]
    state, polls = m.save(), last[0]
    rows = []
    for name, v in VARIANTS + [("original again", None)]:
        m.on_cpu([], None)
        m.load(state)
        m.recompiler(cpu=True, rsp=True)
        last[0] = polls if m.polls == polls else m.polls
        for i in range(K + 1):
            inp = v or orig[i]
            if i == K:
                inp = orig[i] if v is None else v
            step(inp)
        m.recompiler(cpu=False, rsp=True)
        n.hooks(x, frames=VIS)
        m.pad(*inp)
        m.dma_log(True)
        k0, log, t0 = m.rsp_tasks, [], m.u32(sym("gGlobalTimer"))
        for _ in range(VIS):
            m.frame()
            log += m.dma_log(True)
        r = analyse(log, k0, set())
        aft = [w for w in r["writes"] if w[7]]
        rows.append(dict(name=name, end=r["end"], kind=r["kind"], after=aft, imem=[i for i in r["imem"] if i[7]],
                         timer=m.u32(sym("gGlobalTimer")) - t0, data=[m.rdram(w[0] & 0xFFFFF8, 32).hex() if w[0] < 0x400000 else None for w in aft[:2]]))
        print(f"{name:14s} end {r['end'] or 0:x} {r['kind']:9s} timer+{rows[-1]['timer']} after: " +
              " ".join(f"{w[0]:06x}({symbolize(w[0]) if w[0] < 0x400000 else 'out of range'})<-{w[1]:x}+{w[2] + 8:x}" for w in aft[:3]) +
              " imem " + " ".join(f"{i[0]:06x}" for i in rows[-1]["imem"][:2]), flush=True)
    json.dump(dict(seed=seed, g=g, x=x, K=K, rows=rows), open(out, "w"))


main()
