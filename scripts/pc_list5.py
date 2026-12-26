"""S-20: list.k = all 512 program shifts over the level update functions: target 0x24B4E0 with 3600 bytes, and target 0x24B9B8 & ~7 / 0x24BCD8 alone with 0x48 bytes (no side damage).
   list.m = the program copies that stored pictures really make over the level update functions, most frequent first (list end seen in cm)."""
from pc_lib import *
import random
k = [(T, s, L) for s in range(0x1000, 0x2000, 8) for T, L in ((0x24B4E0, 0x5251), (0x24BCD8, 0x41), (0x24B9B8, 0x41), (0x24B3E0, 0x41))]; random.Random(5).shuffle(k); json.dump(k, open(D / "list.k.json", "w"))
c = collections.Counter()
for src in ("ss", "fast"):
    e = np.load(D / f"ev.{src}.npy"); T, s, L = (e[:, i].astype(np.int64) for i in (2, 3, 4)); t = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8); w = (s >> 12 & 1 == 1) & (T >= 0x248000) & (T < 0x24BCF8) & (T + t > 0x24B3E4)
    for x in e[w][:, 2:5].tolist(): c[x[0], x[1] & 0x1FF8, ((x[2] - 1) & ~7) + 1] += 1
json.dump([list(x) for x, _ in c.most_common()], open(D / "list.m.json", "w")); print(len(k), len(c), sum(c.values()), c.most_common(5))
