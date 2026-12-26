"""S-12: does the camera walk (R released, place read poll by poll) give the same place as the whole stored play?  python scripts/rf_t2.py <kind> <count>"""
import sys, random, struct, collections
import fast_lib as L
import rf_render as Q
from rf_render import LK
kind, cnt = int(sys.argv[1]), int(sys.argv[2])
R = Q.rows(kind); random.Random(5).shuffle(R)
w = L.World(); g = w.g
same = collections.Counter()
for q in R[:cnt]:
    real = Q.place(w, q)
    pl = dict(q["plan"]); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    cam = {int(k): v for k, v in q["cam"].items()}
    out = []
    for tag, pp in (("own plan", pl), ("other plan", None)):
        if pp is None:
            pp = dict(R[cnt]["plan"]); pp["signs"] = {int(k): v for k, v in pp["signs"].items()}
        g.t.load(g.s); g.start = len(g.t.log)
        w.leg(pp, 9999, cam, L.F.BASE, q["r0"] - 3)
        got = {}
        for d in range(-3, 4):
            got[d] = w.plain.read(LK + 0x0C, 12)
            if d < 3: w.leg(pp, 9999, cam, q["r0"] + d, q["r0"] + d + 1)
        f = lambda b: struct.unpack(">3f", b)
        best = min(got, key=lambda d: sum(abs(x - y) for x, y in zip(f(got[d]), f(real))))
        dist = sum(abs(x - y) for x, y in zip(f(got[best]), f(real)))
        out.append((tag, best, round(dist, 3)))
        same[tag, best, dist < .01] += 1
    print(q["pic"], q["r0"], out, flush=True)
print(dict(same))
