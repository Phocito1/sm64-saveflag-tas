"""Static collision of a level area, read from the decomp, with the game's own floor lookup rules.

    from mov_geom import Level
    g = Level("castle_grounds", 1); g.floor(x, y, z) -> (height, tri) or None
Rules copied from src/engine/surface_collision.c and surface_load.c: s16 truncation of the query point, floors kept in
descending order of vertex1.y, first hit whose height is at most 78 above y, and a level boundary of 8192.
Dynamic (object) surfaces are not included.
"""
import math
import pathlib
import re

SM64 = pathlib.Path(__file__).resolve().parents[1] / "external/sm64"
NOFLOOR = ("SURFACE_CAMERA_BOUNDARY",)


def s16(v):
    v = int(v) & 0xFFFF   # int() truncates toward zero like trunc.w
    return v - 0x10000 if v & 0x8000 else v


class Tri:
    __slots__ = ("v", "n", "d", "type", "idx")

    def __init__(self, v, typ, idx):
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = v
        nx = (y2 - y1) * (z3 - z2) - (z2 - z1) * (y3 - y2)
        ny = (z2 - z1) * (x3 - x2) - (x2 - x1) * (z3 - z2)
        nz = (x2 - x1) * (y3 - y2) - (y2 - y1) * (x3 - x2)
        m = math.sqrt(nx * nx + ny * ny + nz * nz)
        self.v, self.type, self.idx = v, typ, idx
        if m < 0.0001:
            self.n = None
            return
        self.n = (nx / m, ny / m, nz / m)
        self.d = -(self.n[0] * x1 + self.n[1] * y1 + self.n[2] * z1)

    def height(self, x, z):
        return -(x * self.n[0] + self.n[2] * z + self.d) / self.n[1]


class Level:
    def __init__(self, name, area=1, path=None):
        f = path or SM64 / f"levels/{name}/areas/{area}/collision.inc.c"
        text = f.read_text()
        verts, tris, typ = [], [], None
        for m in re.finditer(r"(COL_VERTEX|COL_TRI_INIT|COL_TRI_SPECIAL|COL_TRI)\(([^)]*)\)", text):
            a = [q.strip() for q in m[2].split(",")]
            if m[1] == "COL_VERTEX":
                verts.append(tuple(int(q, 0) for q in a))
            elif m[1] == "COL_TRI_INIT":
                typ = a[0]
            else:
                tris.append(Tri(tuple(verts[int(q)] for q in a[:3]), typ, len(tris)))
        self.verts = verts
        self.tris = [t for t in tris if t.n]
        self.floors = sorted((t for t in self.tris if t.n[1] > 0.01), key=lambda t: -t.v[0][1])
        self.ceils = sorted((t for t in self.tris if t.n[1] < -0.01), key=lambda t: t.v[0][1])
        self.walls = [t for t in self.tris if -0.01 <= t.n[1] <= 0.01]
        self.boxes = [tuple(int(q) for q in m.groups()) for m in
                      re.finditer(r"COL_WATER_BOX\((-?\d+), *(-?\d+), *(-?\d+), *(-?\d+), *(-?\d+), *(-?\d+)\)", text)]
        # cells of 1024 like the game, for speed (bounding boxes only)
        self.cell = {}
        for t in self.floors:
            xs = [p[0] for p in t.v]
            zs = [p[2] for p in t.v]
            for cx in range((min(xs) + 8192 - 50) >> 10, ((max(xs) + 8192 + 50) >> 10) + 1):
                for cz in range((min(zs) + 8192 - 50) >> 10, ((max(zs) + 8192 + 50) >> 10) + 1):
                    self.cell.setdefault((cx, cz), []).append(t)

    def floor(self, x, y, z):
        x, y, z = s16(x), s16(y), s16(z)
        if not (-8192 < x < 8192 and -8192 < z < 8192):
            return None
        for t in self.cell.get(((x + 8192) >> 10, (z + 8192) >> 10), ()):
            (x1, _, z1), (x2, _, z2), (x3, _, z3) = t.v
            if (z1 - z) * (x2 - x1) - (x1 - x) * (z2 - z1) < 0:
                continue
            if (z2 - z) * (x3 - x2) - (x2 - x) * (z3 - z2) < 0:
                continue
            if (z3 - z) * (x1 - x3) - (x3 - x) * (z1 - z3) < 0:
                continue
            if t.type in NOFLOOR:
                continue
            h = t.height(x, z)
            if y - (h - 78.0) < 0.0:
                continue
            return h, t
        return None

    def water(self, x, z):
        for _, x1, z1, x2, z2, y in self.boxes:
            if min(x1, x2) < x < max(x1, x2) and min(z1, z2) < z < max(z1, z2):
                return y
        return -11000


if __name__ == "__main__":
    import sys
    g = Level(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    print(len(g.floors), "floors", len(g.ceils), "ceilings", len(g.walls), "walls", "water", g.boxes)
    x0, x1, z0, z1, st = (int(v) for v in sys.argv[3:8]) if len(sys.argv) > 7 else (-8192, 8192, -8192, 8192, 512)
    print("height map, y/10; rows z, columns x from", x0, "step", st)
    for z in range(z0, z1 + 1, st):
        row = []
        for x in range(x0, x1 + 1, st):
            f = g.floor(x, 20000, z)
            row.append("   ." if not f else f"{int(f[0] // 10):4d}")
        print(f"{z:6d} " + " ".join(row))
