"""Collision geometry read from RAM (read only): height map as a picture, and a grid path finder. Used by the N-07 route scripts."""
import heapq
import math
import struct

import numpy as np

from n64 import sym


def surfaces(m):
    base, n = m.u32(sym("sSurfacePool")), m.u32(sym("gSurfacesAllocated"))
    raw = m.read(base, n * 0x30)
    out = []
    for i in range(n):
        ty, fo, fl, room, lo, hi = struct.unpack_from(">hhbbhh", raw, i * 0x30)
        v = struct.unpack_from(">9h", raw, i * 0x30 + 0x0A)
        nx, ny, nz, off = struct.unpack_from(">4f", raw, i * 0x30 + 0x1C)
        out.append((ty, v, (nx, ny, nz), off, i))
    return out


class Grid:
    """Floors on a grid. h[layer] = list of floor heights per cell, highest first."""

    def __init__(self, m, x0, x1, z0, z1, step=50):
        self.x0, self.z0, self.step = x0, z0, step
        self.nx, self.nz = (x1 - x0) // step + 1, (z1 - z0) // step + 1
        self.cells = [[[] for _ in range(self.nz)] for _ in range(self.nx)]
        self.walls = []
        for ty, v, n, off, i in surfaces(m):
            if n[1] <= 0.01:
                if n[1] >= -0.01:
                    self.walls.append((v, n, off))
                continue
            xs, zs = v[0::3], v[2::3]
            for ix in range(max(0, math.ceil((min(xs) - x0) / step)), min(self.nx - 1, (max(xs) - x0) // step) + 1):
                for iz in range(max(0, math.ceil((min(zs) - z0) / step)), min(self.nz - 1, (max(zs) - z0) // step) + 1):
                    x, z = x0 + ix * step, z0 + iz * step
                    s = [(zs[a] - z) * (xs[b] - xs[a]) - (xs[a] - x) * (zs[b] - zs[a]) for a, b in ((0, 1), (1, 2), (2, 0))]
                    if all(q >= 0 for q in s):
                        self.cells[ix][iz].append((-(n[0] * x + n[2] * z + off) / n[1], n[1], ty))
        for c in self.cells:
            for q in c:
                q.sort(reverse=True)

    def picture(self, path, below=1e9, marks=(), lo=-1500, hi=1500):
        from rsp_vk import png
        img = np.zeros((self.nz, self.nx, 3), np.uint8)
        for ix in range(self.nx):
            for iz in range(self.nz):
                f = next((c for c in self.cells[ix][iz] if c[0] < below), None)
                if f:
                    g = int(max(0, min(255, (f[0] - lo) / (hi - lo) * 255)))
                    img[iz, ix] = (g, 255 - g, 128) if f[1] > 0.8 else (g, 0, 0)
        for x, z in marks:
            ix, iz = round((x - self.x0) / self.step), round((z - self.z0) / self.step)
            img[max(0, iz - 1):iz + 2, max(0, ix - 1):ix + 2] = 255
        k = max(1, 900 // max(self.nx, self.nz))
        img = img.repeat(k, 0).repeat(k, 1)
        png(path, img.shape[1], img.shape[0], img.tobytes())

    def path(self, start, goal, up=75, minny=0.7, margin=60, ok=None, down=3000, near=150):
        """A* over (ix, iz, layer). start and goal are (x, y, z). Returns way points, or None."""
        wall = np.zeros((self.nx, self.nz), dtype=object)
        blocked = {}

        def bad(ix, iz, y):
            key = ix, iz, round(y / 40)
            if key not in blocked:
                x, z = self.x0 + ix * self.step, self.z0 + iz * self.step
                blocked[key] = any(hit_wall(w, x, y + 60, z, margin) for w in self.near_walls(ix, iz))
            return blocked[key]

        def cell(p):
            ix, iz = round((p[0] - self.x0) / self.step), round((p[2] - self.z0) / self.step)
            best = None
            for ax in range(ix - 2, ix + 3):
                for az in range(iz - 2, iz + 3):
                    if 0 <= ax < self.nx and 0 <= az < self.nz:
                        for l, c in enumerate(self.cells[ax][az]):
                            d = abs(c[0] - p[1]) + 20 * (abs(ax - ix) + abs(az - iz))
                            if best is None or d < best[0]:
                                best = d, (ax, az, l)
            return best[1]
        s, g = cell(start), cell(goal)
        heap, cost, prev = [(0, s)], {s: 0}, {}
        while heap:
            _, c = heapq.heappop(heap)
            if c == g:
                out = [c]
                while c in prev:
                    c = prev[c]
                    out.append(c)
                return [(self.x0 + a * self.step, self.cells[a][b][l][0], self.z0 + b * self.step) for a, b, l in reversed(out)]
            y = self.cells[c[0]][c[1]][c[2]][0]
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    a, b = c[0] + dx, c[1] + dz
                    if (dx or dz) and 0 <= a < self.nx and 0 <= b < self.nz:
                        for l, (h, ny, ty) in enumerate(self.cells[a][b]):
                            if h > y + up or h < y - down:
                                continue
                            if ny < minny or ty == 10 or bad(a, b, h):
                                break
                            n = a, b, l
                            q = cost[c] + math.hypot(dx, dz) + (0 if abs(h - y) < 60 else 2)
                            if q < cost.get(n, 1e9):
                                cost[n], prev[n] = q, c
                                heapq.heappush(heap, (q + math.hypot(a - g[0], b - g[1]), n))
                            break
        self.reached = cost
        return None

    def near_walls(self, ix, iz):
        if not hasattr(self, "wg"):
            self.wg = {}
            for w in self.walls:
                xs, zs = w[0][0::3], w[0][2::3]
                for a in range(int((min(xs) - 150 - self.x0) // self.step), int((max(xs) + 150 - self.x0) // self.step) + 2):
                    for b in range(int((min(zs) - 150 - self.z0) // self.step), int((max(zs) + 150 - self.z0) // self.step) + 2):
                        self.wg.setdefault((a, b), []).append(w)
        return self.wg.get((ix, iz), ())


def hit_wall(w, x, y, z, r):
    v, n, off = w
    if not min(v[1::3]) - 30 <= y <= max(v[1::3]) or abs(n[0] * x + n[1] * y + n[2] * z + off) > r:
        return False
    ax = (2, -1 if n[0] > 0 else 1) if abs(n[0]) > 0.707 else (0, 1 if n[2] > 0 else -1)
    p = (x, z)[ax[0] // 2]
    lo, hi = min(v[ax[0]::3]), max(v[ax[0]::3])
    return lo - 30 <= p <= hi + 30


def thin(path, tol=40):
    """Drop way points that lie on a straight line."""
    out = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1:
            a, b = path[i], path[j]
            L = math.hypot(b[0] - a[0], b[2] - a[2]) or 1
            if all(abs((b[0] - a[0]) * (q[2] - a[2]) - (b[2] - a[2]) * (q[0] - a[0])) / L <= tol for q in path[i:j]):
                break
            j -= 1
        out.append(path[j])
        i = j
    return out
