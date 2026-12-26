"""S-20 step 1: the copies that the pixel model really found in stored pictures and that cover the debug byte with an end before the controllers, and all 512 sources for the target/length pairs that come up often.
    python scripts/pc_list2.py  -> runs/pc/list.c.json, list.d.json"""
from pc_lib import *
import random
c = collections.Counter()
for src in ("ss", "fast"):
    e = np.load(D / f"ev.{src}.npy"); T, s, L = (e[:, i].astype(np.int64) for i in (2, 3, 4)); t = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8); DB = 0x32D58C
    w = (T <= DB) & (T + t > DB) & (s >> 12 & 1 == 1) & ((T + t <= 0x32D5E8) | (T >= 0x32D568))
    for x in e[w][:, 2:5].tolist(): c[x[0], x[1] & 0x1FF8, ((x[2] - 1) & ~7) + 1] += 1
json.dump([list(k) for k, _ in c.most_common()], open(D / "list.c.json", "w"))
d = [(T, s, L) for s in range(0x1000, 0x2000, 8) for T, L in ((0x32C630, 0x5291), (0x32CD68, 0x841), (0x32D568, 0x41), (0x32D588, 1))]
random.Random(2).shuffle(d); json.dump(d, open(D / "list.d.json", "w")); print(len(c), len(d), c.most_common(12))
