"""Critic's read-only check: is the cache line of gDebugLevelSelect (0x8032D580-0x8032D58F, it also holds gNumVblanks) dirty in the CPU cache
while an audio task runs? If it is, an RSP write there is lost when the line is written back. Compared with the 0x8033B250 line.
Input-only movie (runs/rsp_survivor.json) from power-on, real pictures, no memory writes, no state loads.

    python verify/crit_cache_line.py <VIs>
A line is called dirty when the CPU's view differs from RDRAM. gNumVblanks changes every VI, so for its line this is a good sign of dirtiness.
"""
import collections
import struct
import sys

sys.path.insert(0, r"C:\data\N64\scripts")
import rsp_vk  # noqa: F401,E402
from n64 import N64, ROOT, sym  # noqa: E402
from tas import Tas  # noqa: E402

e = Tas.load_movie(ROOT / "runs/rsp_survivor.json")
m = N64()
m.movie(e + [0x00100000] * 3000)
while m.polls < 2249:
    m.frame()
C, run = collections.Counter(), []
print("addresses", hex(sym("gNumVblanks")), hex(sym("gDebugLevelSelect")), "start vi", m.vi)


def look(tag):
    for n, a in (("select", 0x8032D580), ("warp", 0x8033B250)):
        C[tag, n, "dirty" if m.read(a, 16) != m.rdram(a & 0x3FFFFF, 16) else "same"] += 1


def hook(pc):
    if pc == sym("osSpTaskStartGo"):
        d, _ = m.rsp_mem()
        kind = struct.unpack_from(">I", d, 0xFC0)[0]
        run.append(kind)
        if kind == 2:
            look("audio start")
    elif run and run[-1] == 2:
        look("audio end")
        run.append(0)


m.recompiler(cpu=False, rsp=True)
m.on_cpu([sym("osSpTaskStartGo"), sym("handle_sp_complete")], hook)
for _ in range(int(sys.argv[1])):
    m.frame()
print("vi", m.vi, "level", m.s16(sym("gCurrLevelNum")), "timer", m.u32(sym("gGlobalTimer")))
for k, v in sorted(C.items()):
    print(*k, v)
