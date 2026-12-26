"""Worst case use of the surface pools per area: static part plus every live object's collision model loaded at once.
    python scripts/cor_pools.py     (reads the saved states of the movie, writes nothing to the game)"""
import struct
from cor_lib import RUNS, Cor, read
from cor_syms import addr, name
c = Cor(); c.frame(5); seen = {}
P = addr("gObjectPool")
for f in sorted(RUNS.glob("st_*.bin"), key=lambda p: int(p.stem[3:])):
    p = int(f.stem[3:])
    if p < 1000: continue
    c.back(read(f)); r = c.rdram()
    u32 = lambda a: struct.unpack_from(">I", r, a & 0x3fffff)[0]
    s16 = lambda a: struct.unpack_from(">h", r, a & 0x3fffff)[0]
    lv, ar = s16(addr("gCurrLevelNum")), s16(addr("gCurrAreaIndex"))
    tot = 0; who = {}
    for i in range(240):
        o = P + i * 0x260
        if not s16(o + 0x74) & 1: continue
        col = u32(o + 0x218)
        if not 0x80000000 <= col < 0x80400000 or s16(col) != 0x40: continue
        n = s16(col + 2); a = col + 4 + 6 * n; t = 0
        for _ in range(60):
            ty = s16(a)
            if ty == 0x41: break
            k = s16(a + 2); t += k; a += 4 + k * (8 if ty in (4, 0xE, 0x24, 0x25, 0x27, 0x2C, 0x2D) else 6)
        tot += t; who[u32(o + 0x20C)] = who.get(u32(o + 0x20C), 0) + t
    st = u32(addr("gNumStaticSurfaces")), u32(addr("gNumStaticSurfaceNodes"))
    k = (lv, ar)
    if k not in seen or seen[k][1] < tot: seen[k] = (p, tot, st, sorted(who.values())[-6:])
for k, (p, tot, st, w) in sorted(seen.items()): print("level", k[0], "area", k[1], "poll", p, "static", st, "dynamic all", tot, "sum", st[0] + tot, "of 2300", w)
