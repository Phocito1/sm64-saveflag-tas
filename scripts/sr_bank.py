"""S-19: a bank of reachable camera places. Many random C-left / C-right patterns are walked at once with the exact camera model of sr_cam.py; near(place, R poll) gives other press patterns that end close by.
    python scripts/sr_bank.py      test against the scalar model"""
import sys, time
import numpy as np
from sr_cam import Cam, f
Q0, Q1, CELL = 2206, 2236, 16.0


class Bank:
    def __init__(self, n=300000, seed=1, cm=None):
        self.cm = cm = cm or Cam(); r = np.random.default_rng(seed); a, b = 2192, Q1; W = b - a; p = r.uniform(.08, .5, (n, 1))
        c = np.where(r.random((n, W)) < p, r.integers(1, 3, (n, W)), 0).astype(np.int8)
        for i in range(1, W): c[:, i] = np.where((c[:, i] == c[:, i - 1]) & (c[:, i] > 0), 0, c[:, i])       # a button held over two polls is one press
        self.c, self.a = c, a; ring = np.array([cm.ring[d, 0] for d in range(8)], np.float32); d = np.zeros(n, np.int64); x, z = np.full(n, f(cm.p0[0])), np.full(n, f(cm.p0[2])); self.P, self.ix = {}, {}
        for q in range(cm.q0 + 1, Q1):
            if q >= a: k = c[:, q - a]; d = (d + (k == 2) - (k == 1)) % 8
            s = f(cm.K[q]); x = x + (ring[d, 0] - x) * s; z = z + (ring[d, 2] - z) * s
            if q + 1 >= Q0: self.index(q + 1, x.copy(), z.copy())

    def index(self, r0, x, z):
        cx, cz = np.floor(x / CELL).astype(np.int64), np.floor(z / CELL).astype(np.int64); h = cx * 100003 + cz; o = np.argsort(h, kind="stable"); self.P[r0] = x, z; self.ix[r0] = h[o], o.astype(np.int32)

    def cam(self, i, r0): return {self.a + int(k): int(self.c[i, k]) for k in np.nonzero(self.c[i, :r0 - self.a])[0]}

    def y(self, r0): return float(self.cm.Y[r0 - 1, 0])

    def near(self, x, z, r0, rad):
        """numbers of the patterns whose place at R poll r0 is within rad of (x, z)"""
        h, o = self.ix[r0]; k = int(rad // CELL) + 1; cx, cz = int(np.floor(x / CELL)), int(np.floor(z / CELL)); g = []
        for i in range(-k, k + 1):
            for u in range(cz - k, cz + k + 1):
                v = (cx + i) * 100003 + u; a, b = np.searchsorted(h, v), np.searchsorted(h, v + 1)
                if b > a: g.append(o[a:b])
        if not g: return np.zeros(0, np.int64)
        g = np.concatenate(g); X, Z = self.P[r0]; return g[(X[g] - x) ** 2 + (Z[g] - z) ** 2 < rad * rad]


if __name__ == "__main__":
    t = time.time(); b = Bank(300000); print("built", round(time.time() - t, 1), "s"); bad = 0; r = np.random.default_rng(5)
    for _ in range(300):
        i, r0 = int(r.integers(0, 300000)), int(r.integers(Q0, Q1 + 1)); P = b.cm.at(b.cam(i, r0), r0); bad += P != (float(b.P[r0][0][i]), b.y(r0), float(b.P[r0][1][i]))
    print("wrong places", bad, "of 300")
    for r0 in (2210, 2218, 2226, 2236):
        X, Z = b.P[r0]; t = time.time(); k = [len(b.near(float(X[i]), float(Z[i]), r0, 20)) for i in range(50)]; print(r0, "different places", len(np.unique(X.astype(np.float64) * 1e6 + Z)), "median within 20", int(np.median(k)), "ms", round((time.time() - t) * 20, 2))
