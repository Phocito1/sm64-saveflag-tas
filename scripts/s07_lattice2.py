"""S-07 offline: which launch facings allow the single far step at all? For every facing index j (facing -16 j) and start x: speed intervals where 1 to 4 quarter steps land on the elevator image,
the rounded camera angle gives a far pan, and the turning elevator throws him onto the exit. No emulator. python s07_lattice.py [max speed in millions] -> runs/s07/lattice2.json"""
import json, math, struct, sys
import numpy as np
sys.path.insert(0, r"C:\data\N64\search")
from mov_geom import Level
g = Level("vcutm", 1)
d = open(r"C:\data\N64\runs\s07\tables.bin", "rb").read()
SINE = np.frombuffer(d, "<f4", 5120).astype(float)
ATAN = np.frombuffer(d, "<u2", 1025, 20480).astype(int)
VMAX = float(sys.argv[1]) * 1e6 if len(sys.argv) > 1 else 90e6
M, an = 5, 512 * 2 * math.pi / 65536
wrap = lambda a: np.mod(a + 32768, 65536) - 32768
out = []
V = np.arange(40e6, VMAX, 40.0)
for j in range(2, 60):
    s, c = -SINE[(4096 - j) % 4096], -SINE[(4096 - j) % 4096 + 1024]      # direction of movement (speed < 0)
    ex, ez = wrap(V / 4 * s), wrap(V / 4 * c)
    for n in (4, 3, 2, 1):
        dz = n * ez
        pre = (np.abs(n * ex) < 340) & (dz > -50 + M) & (dz < 550 - M) & (np.abs(ez) < 600)
        VV, exx, ezz, dzz = V[pre], ex[pre], ez[pre], dz[pre]
        for x0 in range(1048, 1400, 4):
            x = x0 + n * exx
            ok = (x > 1044 + M) & (x < 1404 - M)
            if n < 4:
                ok &= ~((x + exx > 1040) & (x + exx < 1410) & (dzz + ezz > -56) & (dzz + ezz < 556))
            idx = np.nonzero(ok)[0]
            if not len(idx):
                continue
            for grp in np.split(idx, np.nonzero(np.diff(VV[idx]) > 41)[0] + 1):
                v = VV[grp[len(grp) // 2]]
                D = n * v / 4
                X, Z = D * s, D * c
                q = 0x8000 - ATAN[int(X / -Z * 1024 + .5)]
                th = (q >> 4) * 16 * 2 * math.pi / 65536
                side = -math.cos(th) * X + math.sin(th) * Z
                if side > -80000:
                    continue
                px = x0 + X
                tx, ty = 1224 + (px - 1224) * math.cos(an), -774 - (px - 1224) * math.sin(an)
                fl = g.floor(tx, ty, -6503 + Z)
                if ty < -11200 and fl and "DEATH" in fl[1].type and not -400 < wrap(tx) < 710:
                    out.append(dict(j=j, n=n, x0=x0, v0=VV[grp[0]], v1=VV[grp[-1]], width=VV[grp[-1]] - VV[grp[0]] + 40, side=round(side), X=round(X), ty=round(ty), tx=tx))
json.dump(out, open(r"C:\data\N64\runs\s07\lattice2.json", "w"))
best = {}
for o in out:
    k = (o["j"], o["n"], round(o["v0"], -5))
    if k not in best or best[k]["width"] < o["width"]:
        best[k] = o
xs = {}
for o in out:
    xs.setdefault((o["j"], o["n"], round(o["v0"], -5)), []).append(o["x0"])
for k, o in sorted(best.items()):
    print("facing", -16 * o["j"], "steps", o["n"], "speed %.0f to %.0f" % (o["v0"], o["v1"]), "start x", min(xs[k]), "to", max(xs[k]), "camera x", o["side"], "X", o["X"], "thrown to x", round(float(wrap(o["tx"]))))



