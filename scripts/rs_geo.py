"""S-02: floors and walls near given places, from RAM of a saved state (read only). Text map of floor heights.
    python scripts/rs_geo.py <state> <x0> <x1> <z0> <z1> <step> [below]          text height map, highest floor lower than below"""
import sys
from route_lib import *
import route_geo as G

st, x0, x1, z0, z1, step = sys.argv[1], *map(int, sys.argv[2:7])
below = float(sys.argv[7]) if len(sys.argv) > 7 else 1e9
p = Play().undump(st)
g = G.Grid(p.m, x0, x1, z0, z1, step)
print("env water boxes", p.info())
print("z\\x   " + " ".join(f"{x0 + i * step:5d}" for i in range(g.nx)))
for iz in range(g.nz):
    row = []
    for ix in range(g.nx):
        f = next((c for c in g.cells[ix][iz] if c[0] < below), None)
        row.append("    ." if f is None else f"{f[0]:4.0f}" + (" " if f[1] > 0.9 else "/" if f[1] > 0.6 else "|"))
    print(f"{z0 + iz * step:5d} " + " ".join(row))
