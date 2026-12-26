"""S-07 offline: the reviewer's (S-05 review) solutions from z -6100 and -6003: where does the turning elevator put Mario?
The rotation moves him by -X sin(512) in y and X (cos(512) - 1) in x (platform_displacement.c:123-157). The exit needs a floor under that x."""
import collections, glob, json, math, sys
sys.path.insert(0, r"C:\data\N64\search")
from mov_geom import Level, s16
g = Level("vcutm", 1)
a = 512 * 2 * math.pi / 65536
def throw(x, y=-774.0, cx=1224.0, cy=-774.0):
    X, Y = x - cx, y - cy
    return cx + X * math.cos(a) + Y * math.sin(a), cy - X * math.sin(a) + Y * math.cos(a)
if __name__ == "__main__":
    x, y = throw(2098427)
    print("control, movie: x %.0f y %.0f (emulator: x 2095904, y below -11100)" % (x, y), g.floor(x, y, -2103579))
    c = collections.Counter()
    for f in sorted(glob.glob(r"C:\data\N64\runs\aw_review\place.*.jsonl") + glob.glob(r"C:\data\N64\runs\aw_review\two.*.jsonl")):
        for l in open(f):
            q = json.loads(l)
            x, y = throw(q["p2"][0])
            fl = g.floor(x, y, q["p2"][1])
            c[f.split("\\")[-1], q["exit"], "floor" if fl else "NO FLOOR", s16(x)] += 1
    for k, n in sorted(c.items()): print(k, n)
