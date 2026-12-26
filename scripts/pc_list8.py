"""S-20: list.u = every different SHORT program copy (up to 512 bytes) of the stored pictures into code, data, level and pool memory; short copies leave the game the best chance to live. Order: list ends seen in cm first."""
from pc_lib import *
import bisect, n64
S = sorted((a & 0xFFFFFF, s) for s, a in n64.symbols().items() if a >> 24 == 0x80); K = [a for a, _ in S]
ce = collections.Counter(); [ce.update(v) for v in cm_ends().values()]
c, seen = collections.Counter(), collections.Counter(); G = [(0x400, 0x207900), (0x246000, 0x38F800)]
for src in ("ss", "fast", "rf"):
    e = np.load(D / f"ev.{src}.npy"); T, s, L = (e[:, i].astype(np.int64) for i in (2, 3, 4)); t = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8)
    w = (s >> 12 & 1 == 1) & (t <= 512) & np.any([(T >= a) & (T < b) for a, b in G], axis=0)
    for x in e[w][:, 1:5].tolist(): k = (x[1], x[2] & 0x1FF8, ((x[3] - 1) & ~7) + 1); c[k] += 1; seen[k] += ce[x[0]]
L = sorted(c, key=lambda k: (-seen[k], -c[k])); json.dump([list(k) for k in L], open(D / "list.u.json", "w"))
print("different", len(L), "copies", sum(c.values()), "with a list end of cm", sum(v > 0 for v in seen.values()))
q = collections.Counter(S[bisect.bisect(K, k[0]) - 1][1] if k[0] >= 0x246000 else "pools" for k in L if k[0] >= 0x1D0000); print(len(q), q.most_common(60))
