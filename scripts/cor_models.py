"""Stale model census: which entries of gLoadedGraphNodes point into free main pool memory in each level of the movie, and which objects use one.
    python scripts/cor_models.py   (reads saved states only)"""
import re, struct
from cor_lib import RUNS, Cor, read
from cor_syms import addr
from n64 import ROOT
ids = {}
for l in open(ROOT / "external/sm64/include/model_ids.h", encoding="utf-8", errors="replace"):
    m = re.match(r"#define (MODEL_\w+)\s+(0x[0-9A-Fa-f]+|\d+)", l)
    if m: ids.setdefault(int(m[2], 0), []).append(m[1])
c = Cor(); c.frame(5); done = set()
T = addr("gLoadedGraphNodes"); P = addr("gObjectPool")
for f in sorted(RUNS.glob("st_*.bin"), key=lambda p: int(p.stem[3:])):
    p = int(f.stem[3:])
    if p < 1000: continue
    c.back(read(f)); r = c.rdram()
    u32 = lambda a: struct.unpack_from(">I", r, a & 0x3fffff)[0]
    s16 = lambda a: struct.unpack_from(">h", r, a & 0x3fffff)[0]
    lv = s16(addr("gCurrLevelNum")); L, R = u32(addr("sPoolListHeadL")), u32(addr("sPoolListHeadR"))
    base = u32(T) if 0x80000000 <= u32(T) < 0x80400000 and u32(u32(T)) == 0 else T
    tab = [u32(base + 4 * i) for i in range(256)]
    stale = [i for i, v in enumerate(tab) if L + 16 <= v < R]
    use = []
    for i in range(240):
        o = P + i * 0x260
        if s16(o + 0x74) & 1 and L + 16 <= u32(o + 0x14) < R: use.append((i, hex(u32(o + 0x14)), [hex(k) for k in range(256) if tab[k] == u32(o + 0x14)]))
    k = (lv, tuple(stale), bool(use))
    if k in done: continue
    done.add(k)
    print("poll", p, "level", lv, "free", hex(L), hex(R), "stale ids", len(stale), "objects using one", use[:6])
    print("   ", [(hex(i), hex(tab[i]), ids.get(i, ["?"])[:3]) for i in stale])
