"""S-02: list near-vertical walls that cross a height range inside a rectangle (read only, from a saved state).
    python scripts/rs_walls.py <state> <x0> <x1> <z0> <z1> <ylo> <yhi>"""
import sys
from route_lib import *
import route_geo as G
st, x0, x1, z0, z1, lo, hi = sys.argv[1], *map(int, sys.argv[2:8])
p = Play().undump(st)
seen = {}
for ty, v, n, off, i in G.surfaces(p.m):
    if abs(n[1]) > 0.35 or min(v[1::3]) > lo or max(v[1::3]) < hi: continue
    if max(v[0::3]) < x0 or min(v[0::3]) > x1 or max(v[2::3]) < z0 or min(v[2::3]) > z1: continue
    pts = sorted({(v[k], v[k + 2]) for k in (0, 3, 6)})
    a, b = pts[0], pts[-1]
    k = (a, b)
    ys = min(v[1::3]), max(v[1::3])
    seen.setdefault(k, []).append((ys, round(math.degrees(math.atan2(n[0], n[2]))), round(n[1], 2), ty, [tuple(v[q:q + 3]) for q in (0, 3, 6)]))
for k in sorted(seen):
    for q in seen[k]:
        print(k[0], k[1], "len %.0f" % math.dist(*k), "y", q[0], "normal deg", q[1], "ny", q[2], "type", q[3], q[4])
