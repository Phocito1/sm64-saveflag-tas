"""S-20: list.n = every program copy that the stored pictures make into code, data and level memory, most frequent first (all list ends)."""
from pc_lib import *
c = collections.Counter(); G = [(0x5F000, 0x1C1000), (0x207900, 0x208000), (0x246000, 0x38F800)]
for src in ("ss", "fast", "rf"):
    e = np.load(D / f"ev.{src}.npy"); T, s = e[:, 2], e[:, 3]; w = (s >> 12 & 1 == 1) & np.any([(T >= a) & (T < b) for a, b in G], axis=0)
    u, k = np.unique(np.stack([e[w][:, 2], e[w][:, 3] & 0x1FF8, ((e[w][:, 4] - 1) & 0xFFF8) + 1], 1), axis=0, return_counts=True)
    for x, y in zip(u.tolist(), k.tolist()): c[tuple(x)] += y * (5 if src == "fast" else 1)
L = c.most_common(); t = sum(c.values()); print(len(L), {n: round(sum(v for _, v in L[:n]) / t, 3) for n in (5000, 20000, 50000, 100000)}); json.dump([list(k) for k, _ in L[:120000]], open(D / "list.n.json", "w"))
