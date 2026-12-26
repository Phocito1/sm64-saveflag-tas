"""RESEARCH ONLY (forced state, L2). Show that pixels of framebuffer 1 choose the RSP write made by the "silent" derail.

The sound position is forced, and the pixels are poked into RDRAM (the headless core draws no picture).
    python scripts/rsp_fb_inject.py [wait] [x]
"""
import struct
import sys

from rsp_lib import be32, symbolize
from rsp_natural import Natural, pattern
from n64 import sym

wait = int(sys.argv[1]) if len(sys.argv) > 1 else 61
x = float(sys.argv[2]) if len(sys.argv) > 2 else -80000.0
FB1 = 0x3B5000
n = Natural(wait)
m = n.m


def run(pokes=(), frames=1, vis=24):
    m.load(n.state)
    m.recompiler(cpu=False, rsp=True)
    n.hooks(x, frames=frames)
    for a, v in pokes:
        m.w32(0xA0000000 | a, v)
    t0, log = m.u32(sym("gGlobalTimer")), []
    m.dma_log(True)
    snap = None
    for i in range(vis):
        m.pad(*pattern(wait + i))
        m.frame()
        log += [e + (i,) for e in m.dma_log(True)]
    return log, m.u32(sym("gGlobalTimer")) - t0, m.rsp_reg(33), m.rsp_reg(32), m.rdram()


# 1. find where the list ends: the long read tells
frames = 3
log, *_ = run(frames=frames)
long = [e for e in log if e[4] == 255 and not e[0]]
if not long:
    sys.exit("no long read in this case")
end = long[0][1]
last = end + 255 * (0x1000 + 0xFF8)
print(f"list end {end:06x}; last row {last:06x} = framebuffer 1 offset {last - FB1:05x}, line {(last - FB1) / 640:.2f}")


def dmem(a):
    return last + ((a - 0x380) & 0xFFF)


def picture(dram, count, src, data, op=0x06, target=0x1254):
    """Pixel pokes for one SAVEBUFF: DMEM[src..] -> RDRAM dram, count bytes."""
    words = {0x380: op << 24, 0x384: dram & 0xFFFFFF, 0x360: src, 0x364: count << 16}
    table = 0x10 + 2 * op
    words[table & ~3] = target if table & 2 else target << 16
    for i, w in enumerate(data):
        words[src + 4 * i] = w
    return [(dmem(a), w) for a, w in words.items()]


for name, dram, data in (
        ("A", 0x0033B21C, [0x11112222, 0x33334444, 0x55556666, 0x77778888]),
        ("B: other address pixels", 0x001C2000, [0x11112222, 0x33334444, 0x55556666, 0x77778888]),
        ("C: other data pixels", 0x001C2000, [0xDEADBEEF, 0x80246000, 0x00000001, 0xCAFEF00D])):
    pokes = picture(dram, 16, 0x800, data)
    log, timer, halted, pc, ram = run(pokes, frames=frames)
    w = [e for e in log if e[0] and (e[1] & 0xFFFFF8) == (dram & 0xFFFFF8)]
    k = next((i for i, e in enumerate(log) if e[4] == 255 and not e[0]), None)
    after = [(("WRITE" if e[0] else "read") + f" {e[1]:06x}<>{e[2]:04x}+{e[3]:x} vi{e[8]}") for e in log[k:k + 4]] if k is not None else None
    print(name, "| wanted", hex(dram), symbolize(dram), "| writes there", [(hex(e[1]), hex(e[2]), e[3] + 8, "vi", e[8]) for e in w][:4],
          "| RDRAM now", " ".join(f"{be32(ram, (dram & 0xFFFFF8) + 4 * i):08x}" for i in range(4)), "| DMAs from the long read on:", after,
          f"| timer+{timer} halted {halted} pc {pc:03x}")
