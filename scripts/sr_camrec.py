"""S-19 tooling: record the camera (goal place, place) poll by poll for random C presses in the cs family's walk. States of an input-only run, no RAM write.   python scripts/sr_camrec.py <walks> <seed>  -> runs/sr/camrec.pkl"""
import pickle, random, sys, struct
from sr_lib import *
from n64 import sym
import rf_render as Q
rd = lambda m, a, n=3: struct.unpack(">%df" % n, m.read(a, 4 * n))
LK, GM, CAM, B0 = sym("gLakituState"), sym("gMarioStates"), sym("gCamera"), L.F.BASE
w = L.World(); g, m = w.g, w.plain; rng = random.Random(int(sys.argv[2])); R = Q.rows(0); out = []; R0 = R[0]["plan"]
for i in range(int(sys.argv[1])):
    pl = dict(R0 if i % 2 else rng.choice(R)["plan"]); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}; cam, q = {}, B0 + 2 + rng.randint(0, 6)
    while q < 2236:
        if rng.random() < .85: cam[q] = rng.choice((1, 2) if i % 3 else (1, 2, 1, 2, 4))
        q += rng.randint(2, 9)
    g.t.load(g.s); g.start = len(g.t.log); rec = []
    for q in range(B0 + 1, 2237):
        c = m.u32(CAM); rec.append((q - 1, dict(cpos=rd(m, c + 16), P=rd(m, LK + 0xC), M=rd(m, GM + 0x3C)))); w.leg(pl, 9999, cam, q - 1, q)
    out.append((cam, rec)); print(i, sorted(cam.items())[:6], [round(v, 2) for v in rec[-1][1]["P"]], flush=True)
pickle.dump(out, open(D / "camrec.pkl", "wb"))
