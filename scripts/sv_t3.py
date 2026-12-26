"""S-18 test 3: colour census. In class A (entry in the middle of RESAMPLE) the write address is a pixel pair as it is, (p1 & 0xFF) << 16 | p2. Which pairs near 0x32D5xx exist in the stored pictures, anywhere in lines 160 to 201?"""
import collections, glob, sys, time
from sv_lib import *
t0 = time.time(); step = int(sys.argv[1]) if len(sys.argv) > 1 else 20
C1, C2, near, H, n, K = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), 0, collections.Counter()
files = sorted(glob.glob(str(ROOT / "runs/ss/strips.13*.jsonl")))
def take(fb, a, b):
    global n
    n += 1; p = np.frombuffer(fb[640 * a:640 * b], ">u2").astype(np.uint32); w = p.reshape(-1, 2); v = (w[:, 0] & 0xFF) << 16 | w[:, 1]
    u, c = np.unique(p, return_counts=True)
    for x, y in zip(u.tolist(), c.tolist()): H[x] += y
    for x in v[(v >= 0x32D000) & (v < 0x32E000)].tolist(): near[hex(x)] += 1
    K["p1 low byte 32"] += int(((w[:, 0] & 0xFF) == 0x32).sum()); K["p2 in D570-D57F"] += int(((w[:, 1] & 0xFFF0) == 0xD570).sum()); K["words"] += len(v); K["bank 32"] += int((v >> 16 == 0x32).sum())
for q, fb in strips(files, step): take(fb, 160, 202)
print("strips S-11", n, dict(K), "near", near.most_common(30), round(time.time() - t0))
top = H.most_common(30); tot = sum(H.values()); print("colours", len(H), [(f"{x:04x}", (x >> 11, x >> 6 & 31, x >> 1 & 31, x & 1), round(c / tot, 4)) for x, c in top])
print("alpha 0 share", sum(c for x, c in H.items() if not x & 1) / tot)
print("like p2 (r 24-28, g 19-23, b 26-31)", sum(c for x, c in H.items() if 24 <= x >> 11 <= 28 and 19 <= x >> 6 & 31 and (x >> 6 & 31) <= 23 and (x >> 1 & 31) >= 26))
print("b > r+3", sum(c for x, c in H.items() if (x >> 1 & 31) > (x >> 11) + 3) / tot, "black", H[1] / tot, H[0] / tot, "high byte 0", sum(c for x, c in H.items() if x < 256) / tot)
P = rfpics(); H.clear(); near.clear(); K.clear(); n = 0
for k, (fb, j) in P.items(): take(fb, 158, 200)
tot = sum(H.values()); print("S-12", n, dict(K), near.most_common(10), [(f"{x:04x}", (x >> 11, x >> 6 & 31, x >> 1 & 31, x & 1), round(c / tot, 3)) for x, c in H.most_common(25)])
k = 0
for q, fb in strips(files[:6], 9001): png(D / f"strip{k}.png", fb, 160, 202, 3); k += 1
for i, (nm, (fb, j)) in enumerate(list(P.items())[:3]): png(D / f"rf{i}.png", fb, 155, 203, 3)
print(k)
