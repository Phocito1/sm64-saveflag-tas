"""S-20: where do the program copies of the stored pictures go? Frequent targets inside 4 MB, by memory region, with bytes covered. python scripts/pc_where.py -> runs/pc/list.w.json (most frequent real copies outside the harmless regions)"""
from pc_lib import *
import re, bisect
sy = []
for l in open(ROOT / "external/sm64/build/us/sm64.us.map"):
    m = re.match(r"\s+0x0*([0-9a-f]{8})\s+([A-Za-z_]\w*)\s*$", l)
    if m and 0x80000000 <= int(m[1], 16) < 0x80400000: sy.append((int(m[1], 16) & 0xFFFFFF, m[2]))
sy.sort(); K = [a for a, _ in sy]; name = lambda a: sy[max(0, bisect.bisect_right(K, a) - 1)][1]
c = collections.Counter(); N = 0
for src in ("ss", "fast", "rf"):
    e = np.load(D / f"ev.{src}.npy"); N += len(e); w = e[:, 2] < 0x400000
    u, k = np.unique(np.stack([e[w][:, 2], e[w][:, 3] & 0x1FF8, ((e[w][:, 4] - 1) & 0xFFF8) + 1], 1), axis=0, return_counts=True)
    for x, y in zip(u.tolist(), k.tolist()): c[tuple(x)] += y
print("copies", N, "inside 4 MB", sum(c.values()), "different", len(c))
REG = [(0, 0x400, "exception vectors"), (0x400, 0x25C00, "gZBuffer"), (0x25C00, 0x5F000, "low"), (0x5F000, 0x1C1000, "main pool (level data, segments)"), (0x1C1000, 0x201000, "audio heap"), (0x201000, 0x207700, "stacks, yield"), (0x207700, 0x207900, "save buffer"), (0x207900, 0x246000, "gfx pools, stacks"), (0x246000, 0x32C000, "main code"), (0x32C000, 0x339000, "main data"), (0x339000, 0x378800, "main bss"), (0x378800, 0x38F800, "engine code/data"), (0x38F800, 0x400000, "framebuffers")]
r = collections.Counter(); p = collections.Counter()
for (T, s, L), v in c.items():
    g = next(n for a, b, n in REG if a <= T < b); r[g, bool(s & 0x1000)] += v
    if s & 0x1000: p[T] += v
print(*sorted(r.items(), key=lambda x: -x[1]), sep="\n")
print("targets", len(p)); print([(hex(t), v, name(t)) for t, v in p.most_common(400) if 0x201000 <= t < 0x38F800][:80])
L = [(k, v) for k, v in c.most_common() if k[1] & 0x1000 and (0x5F000 <= k[0] < 0x1C1000 or 0x201000 <= k[0] < 0x38F800)]
json.dump([list(k) for k, v in L[:4000]], open(D / "list.w.json", "w")); print("list", len(L), "weight of first 1000", sum(v for _, v in L[:1000]) / sum(v for _, v in L))
