"""S-08: how large is the region of camera places around a good picture? TOOLING ONLY (RAM writes, L2). python scripts/xh_region.py <x> <y> <z> <seed>"""
import collections, random, struct, sys
import xh_lib as H
from xh_lib import L, D, HEAD
from xh_render import Render, LK
C, rng, w, E, t = [float(v) for v in sys.argv[1:4]], random.Random(int(sys.argv[4])), H.Exit(), L.Eval(), None
E.ev.add(*L.P_first())
sid = [i for _, i, _ in H.states(E)[:1]]
ends = [e for e, _ in H.ends()]
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284)
    t = x and w.finish(x["dec"], {}, 2284, 2260)
r = Render(w, t); r.many([r.P0] * 2)
def test(Ps):
    fbs = [bytes(640 * H.ROW0) + s + bytes(L.FBN - 640 * H.ROW1) for s in r.many([struct.pack(">3f", *p) for p in Ps])]
    o = [[] for _ in Ps]
    for h in L.cells(E, sid, fbs, ends, 1):
        o[h[1]].append((hex(h[2]), f"{h[7]:08x}", L.stars(h[5:])[1]))
    return o
ends = [int(sys.argv[5], 16)]
import time; t0 = time.time(); c, best = collections.Counter(), []
while time.time() - t0 < float(sys.argv[6]):
    R0 = rng.choice((.7, 1.2, 2, 3))
    Ps = [[C[i] + rng.uniform(-R0, R0) for i in range(3)] for _ in range(100)]
    for p, v in zip(Ps, test(Ps)):
        for q in v:
            c[q[1], q[2]] += 1
            if q[2] < 52 and int(q[1], 16) & 0x200:
                best.append((q[2], q[1], [round(p[i] - C[i], 2) for i in range(3)]))
print(sorted(c.items(), key=lambda q: q[0][1])[:12]); print(sorted(best)[:25])
