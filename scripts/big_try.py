"""RESEARCH ONLY (L2). First look at forced big writes on the natural silent derail of runs/mov_trig_idx1.json."""
import time

from big_lib import *

b = Big()
show = lambda w: [("W", hex(e[1]), hex(e[2]), hex(e[3] + 8), e[4] + 1, hex(e[5]), "pc", hex(e[6]), "task", e[7]) for e in w[:3]] + [len(w)]
print("natural log", [(("W" if e[0] else "R"), hex(e[1]), hex(e[2]), hex(e[3] + 8), e[4] + 1, hex(e[5])) for e in b.natural if e[4]][:12])
Z = bytes(0x1000)
CASES = {
    "natural": None,
    "natural again": None,
    "zero picture": b.image(Z),
    "mid SAVEBUFF 825c, A=0x24aee8-0x1fd808 natural picture": b.image(handler=0x825C, w1=(0x24AEE8 - 0x1FD808), seg=0),
    "same, zero image": b.image(Z, handler=0x825C, w1=(0x24AEE8 - 0x1FD808), w0=0x01000000),
    "mid SAVEBUFF, A=0x600000 (out of RDRAM)": b.image(Z, handler=0x825C, w1=0x600000, w0=0x01000000),
    "dma_write_start 41c8 natural picture": b.image(handler=0x41C8),
}
for n, d in CASES.items():
    t = time.time()
    w, r = b.go(d)
    print("--", n, f"[{time.time() - t:.1f}s]", show(w), r)
    print("    ", b.threads(), flush=True)
