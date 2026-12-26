"""Question C of H-0002: which (speed, yaw) put an air quarter step on a valid floor, main map and parallel universes.

    python search/mov_solver.py <level> <area> [cell=128]
An air quarter step moves Mario by d = speed/4. If the target has no floor the step counts as a wall
(src/game/mario_step.c), which zeroes a backwards long jump. So a usable d must join two points that both have floor.
The set of all such d is the floor footprint correlated with itself, repeated every 65536 units.
Part 1 uses a grid (cell units) grown by one cell, so a d reported as impossible is impossible up to that margin.
Part 2 checks a sample of exact (start, speed, yaw) with the game's floor lookup on all four quarter steps.
Static surfaces only.
"""
import math
import sys
import numpy as np
from mov_geom import Level

name, area = sys.argv[1], int(sys.argv[2])
C = int(sys.argv[3]) if len(sys.argv) > 3 else 128
g = Level(name, area)
N = 16384 // C
foot = np.zeros((N, N), bool)          # [z, x]
for iz in range(N):
    for ix in range(N):
        for ox in (0.25, 0.75):
            for oz in (0.25, 0.75):
                if g.floor(-8192 + (ix + ox) * C, 30000, -8192 + (iz + oz) * C):
                    foot[iz, ix] = True
zs, xs = np.nonzero(foot)
print(f"{name} {area}: footprint x {-8192 + xs.min() * C}..{-8192 + (xs.max() + 1) * C} "
      f"z {-8192 + zs.min() * C}..{-8192 + (zs.max() + 1) * C}, {foot.mean() * 100:.0f}% of the 16384 square")
F = np.fft.rfft2(foot.astype(float), (2 * N, 2 * N))
cor = np.rint(np.fft.irfft2(F * np.conj(F), (2 * N, 2 * N)))
ok = cor > 0
for ax in (0, 1):
    ok = ok | np.roll(ok, 1, ax) | np.roll(ok, -1, ax)
iz, ix = np.nonzero(ok)
dx = ((ix + N) % (2 * N) - N) * C
dz = ((iz + N) % (2 * N) - N) * C
r = np.hypot(dx, dz)
print(f"main map: largest usable |d| {r.max():.0f} -> speed {4 * r.max():.0f}")
best = {}
for a in range(0, 3):
    for b in range(0, 3):
        if a or b:
            for sa in {a, -a}:
                for sb in {b, -b}:
                    q = np.hypot(dx + 65536 * sa, dz + 65536 * sb)
                    k = (max(a, b), min(a, b))
                    lo, hi = best.get(k, (1e18, 0))
                    best[k] = min(lo, q.min()), max(hi, q.max())
for k, (lo, hi) in sorted(best.items()):
    print(f"PU offset {k}: |d| {lo:.0f}..{hi:.0f} -> speed {4 * lo:.0f}..{4 * hi:.0f}")
near = min(v[0] for v in best.values())
print(f"gap in |d|, any direction: {r.max():.0f}..{near:.0f}, ratio {near / r.max():.2f}; one long jump multiplies speed by 1.5")

# part 2: exact check of whole frames near one PU
rng = np.random.default_rng(1)
pts = [(-8192 + (x + .5) * C, -8192 + (z + .5) * C) for z, x in zip(zs, xs)]
pts = [p for p in pts if g.floor(p[0], 30000, p[1])]


def frame(p, vx, vz):
    x, z = p
    for _ in range(4):
        x, z = np.float32(x + vx / 4), np.float32(z + vz / 4)
        f = g.floor(float(x), 30000, float(z))
        if not f:
            return False
    return True


for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)):
    hits, n = [], 20000
    for _ in range(n):
        p = pts[rng.integers(len(pts))]
        ex, ez = rng.uniform(-6000, 6000, 2)
        vx, vz = 4 * (65536 * a + ex), 4 * (65536 * b + ez)
        if frame(p, vx, vz):
            hits.append((math.hypot(vx, vz), math.degrees(math.atan2(vx, vz))))
    if hits:
        h = np.array(hits)
        print(f"PU per quarter step ({a},{b}): {len(hits)}/{n} random (start, speed, yaw) keep floor on all 4 steps; "
              f"speed {h[:, 0].min():.0f}..{h[:, 0].max():.0f} yaw {h[:, 1].min():.1f}..{h[:, 1].max():.1f} deg")
    else:
        print(f"PU per quarter step ({a},{b}): 0/{n}")
