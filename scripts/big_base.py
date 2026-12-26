"""RESEARCH ONLY (L2). Is the input-only survivor runs/rsp_survivor.json usable as a base for forced picture commands? Prints the base run."""
import time
from big_lib import *
b = Big(RUNS / "rsp_survivor.json", start=2248)
print("pre picture handler", b.picture[0x10 + 2 * (b.picture[0x380] & 0x7F):][:2].hex(), "fd0", b.picture[0xFD0:0xFD4].hex(), "f90", b.picture[0xF90:0xFB0].hex())
for n in ("natural", "natural again"):
    t = time.time(); w, r = b.go(None, vis=400)
    print(n, f"{time.time()-t:.1f}s", r, [(hex(e[1]), hex(e[2]), hex(e[3] + 8), e[4] + 1, e[7]) for e in w]); print("   ", b.threads())
# what sits at 0x1962d0 and what the write leaves
b.m.load(b.state); a = b.m.rdram(0x196200, 0x200); b.m.frame(6); c = b.m.rdram(0x196200, 0x200)
print("before", a[0xD0:0xF0].hex()); print("after ", c[0xD0:0xF0].hex()); print("context", a[0x90:0x120].hex())
print("pool heads", [(k, hex(b.m.u32(sym(k)))) for k in ("sPoolStart", "sPoolEnd", "sPoolFreeSpace", "sPoolListHeadL", "sPoolListHeadR")])
