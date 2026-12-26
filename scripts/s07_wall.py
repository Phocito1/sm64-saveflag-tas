"""S-07 offline: the wall that stops the long jump chain at z -6503, and the bound on where a chain can end."""
import sys
sys.path.insert(0, r"C:\data\N64\search")
from mov_geom import Level
g = Level("vcutm", 1)
for t in g.walls:
    zs, xs, ys = [p[2] for p in t.v], [p[0] for p in t.v], [p[1] for p in t.v]
    if max(zs) - min(zs) < 60 and -6620 < min(zs) < -6480 and min(xs) < 1404 and max(xs) > 1044 and min(ys) < -774 and max(ys) > -1600:
        print("wall", t.type, t.v, "normal", [round(a, 2) for a in t.n])
for z in (-6540, -6552, -6553, -6554, -6560, -6600):
    print("floor at x 1200 z", z, g.floor(1200, -800, z) and g.floor(1200, -800, z)[0])
# before the first quarter step of speed 1.5 v past the edge he made at least one jump frame (1 quarter step) and one landing frame (4) at v, all on a platform 606 deep
v = 606 / 1.25
print("largest v", v, "largest first step over the edge", 1.5 * v / 4, "so z at most", -6553 + 1.5 * v / 4)
