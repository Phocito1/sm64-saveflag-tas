"""RESEARCH ONLY (forced state). Save IMEM, scalar registers and the DMEM tail at the first long read of a silent derail,
for rsp_sim.py. Also checks the simulator against the real core: same picture, same DMAs.

    python scripts/rsp_snap.py [wait] [x]
"""
import json
import sys

import rsp_vk  # noqa: F401  (real pictures)
from rsp_lib import RUNS
from rsp_natural import Natural, pattern

wait = int(sys.argv[1]) if len(sys.argv) > 1 else 61
x = float(sys.argv[2]) if len(sys.argv) > 2 else -80000.0
n = Natural(wait)
m = n.m
m.recompiler(cpu=False, rsp=False)
n.hooks(x, frames=3)
got = {}


def rsp(pc, ins):
    if pc == 0x0B8 and "regs" not in got and m.rsp_reg(27) == 0:
        d, im = m.rsp_mem()
        if any(d[0x10:0x30]):  # the dispatch table must be gone
            return
        got.update(regs=[m.rsp_reg(i) for i in range(32)], tail=d[0xF90:].hex(), imem=im.hex(), rdram=m.rdram(), vi=m.vi,
                   nonzero=sum(1 for b in d if b))


m.on_rsp(rsp)
m.dma_log(True)
log = []
for i in range(6):
    m.pad(*pattern(wait + i))
    m.frame()
    log += m.dma_log(True)
if "regs" not in got:
    sys.exit("no silent derail here")
ram = got.pop("rdram")
json.dump(got, open(RUNS / "rsp_silent_regs.json", "w"))
print("regs", [hex(v) for v in got["regs"]], "vi", got["vi"], "nonzero dmem bytes", got["nonzero"])
from rsp_sim import load_snap, silent  # noqa: E402
end = got["regs"][28]
s, why = silent(ram, end, load_snap(RUNS / "rsp_silent_regs.json"))
print("sim: stop", why[0], hex(why[1]), "after", why[2], "dma", [(a, hex(b), hex(c), hex(d_), e, hex(f)) for a, b, c, d_, e, f in s.dma[:10]])
k = next(i for i, e in enumerate(log) if e[4] == 255 and not e[0] and e[1] == end)
print("core:", [("W" if e[0] else "R", hex(e[1]), hex(e[2]), hex(e[3] + 8), e[4], hex(e[5])) for e in log[k:k + 10]])
