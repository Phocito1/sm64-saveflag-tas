"""S-19: the camera of the glitch walk in the game's own arithmetic, without emulator (after class Cam of ss_guide.py, S-11), for the cs family. Presses: 1 = C-right, 2 = C-left, 4 = C-down.
    python scripts/sr_cam.py      test against runs/sr/camrec.pkl"""
import collections, pathlib, pickle
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
f = np.float32


class Cam:
    def __init__(self, rec=None):
        rec = rec or pickle.load(open(ROOT / "runs/sr/camrec.pkl", "rb")); G, K = {}, {}; self.clash = collections.Counter()
        for cam, r in rec:                                              # goal place after poll q for (quarter turns, zoomed out)
            for (q, x), key in zip(r[1:], self.keys(cam, r[0][0], r[-1][0])):
                v = x["cpos"]
                if (q,) + key in G and G[(q,) + key] != v: self.clash[q] += 1
                G.setdefault((q,) + key, v)
        b0 = int(np.frombuffer(f(.3).tobytes(), np.int32)[0])
        for i in range(1, len(rec[0][1])):
            for j in range(3, -400, -1):
                k = np.frombuffer(np.int32(b0 + j).tobytes(), np.float32)[0]
                if all(float(f(f(r[i - 1][1]["P"][c]) + f(f(f(r[i][1]["cpos"][c]) - f(r[i - 1][1]["P"][c])) * k))) == r[i][1]["P"][c] for _, r in rec for c in (0, 2)): K[rec[0][1][i][0]] = k; break
        self.ring = {}; self.odd = 0
        for (q, d, z), v in G.items():
            if z == 0: self.odd += self.ring.setdefault((d, 0), v)[::2] != v[::2]
        self.G, self.K, self.q0, self.p0 = G, K, rec[0][1][0][0], rec[0][1][0][1]["P"]; self.Y = {(q, k[1]): x["P"][1] for cam, r in rec for (q, x), k in zip(r[1:], self.keys(cam, r[0][0], r[-1][0]))}

    @staticmethod
    def keys(cam, q0, q1):
        d, z, o = 0, 0, []
        for q in range(q0 + 1, q1 + 1):
            c = cam.get(q, 0) if cam.get(q - 1, 0) != cam.get(q, 0) else 0
            if c == 2: d += 1
            if c == 1: d -= 1
            if c == 4: z = 1
            o.append((d % 8, z))
        return o

    def at(self, cam, r0):
        """camera place after poll r0 - 1 (R held from r0), or None when the table has no such goal"""
        x, y, z = map(f, self.p0)
        for q, key in zip(range(self.q0 + 1, r0), self.keys(cam, self.q0, r0 - 1)):
            g = self.ring.get(key) if key[1] == 0 else None; k = self.K.get(q)
            if g is None or k is None: return None
            x = f(x + f(f(f(g[0]) - x) * k)); z = f(z + f(f(f(g[2]) - z) * k)); y = self.Y.get((q, key[1]), y)
        return float(x), float(y), float(z)


if __name__ == "__main__":
    rec = pickle.load(open(ROOT / "runs/sr/camrec.pkl", "rb")); c = Cam(rec); print("clashes of goal places per poll", dict(c.clash)); print("polls without speed", [q for q, _ in rec[0][1][1:] if q not in c.K]); n = collections.Counter(); bad = []
    for cam, r in rec:
        z = 4 in cam.values()
        for i in range(2, len(r), 5):
            P = c.at(cam, r[i][0] + 1); n["zoom" if z else "plain", "none" if P is None else tuple(P) == tuple(r[i][1]["P"])] += 1
            if P is not None and tuple(P) != tuple(r[i][1]["P"]) and len(bad) < 8: bad.append((r[i][0], P, r[i][1]["P"]))
    print(dict(n)); print(*bad, sep="\n"); print("ring", len(c.ring), "goal places off the ring", c.odd); print("cells", len(c.G), "of", (len(rec[0][1]) - 1) * 16)
    print("goal", [(q, c.G.get((q, 0, 0))) for q in (2195, 2205, 2215, 2230)], "M", [rec[0][1][i][1]["M"] for i in (3, 15, 30)])
