"""List the static VCUtM floors Mario can stand on in the height range of the elevators, and their slopes."""
import sys
from mov_geom import Level

lo, hi = float(sys.argv[1]), float(sys.argv[2])
g = Level("vcutm", 1)
for t in g.floors:
    ys = [p[1] for p in t.v]
    if max(ys) >= lo and min(ys) <= hi:
        a = abs((t.v[1][0] - t.v[0][0]) * (t.v[2][2] - t.v[0][2]) - (t.v[2][0] - t.v[0][0]) * (t.v[1][2] - t.v[0][2])) / 2
        print(t.type[8:], "ny %.3f" % t.n[1], "area %d" % a, "y", min(ys), max(ys), "x", min(p[0] for p in t.v),
              max(p[0] for p in t.v), "z", min(p[2] for p in t.v), max(p[2] for p in t.v))
