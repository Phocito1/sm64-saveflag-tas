"""S-08: control: camera places from the picture walk of xh_fast.py, drawn by Render, against real input with other speeds. SEARCH ONLY (L2). python scripts/xh_vwalk.py <seed> <count>"""
import random, sys
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, R
from xh_render import Render, LK
rng, w, t = random.Random(int(sys.argv[1])), H.Exit(), None
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284)
    t = x and w.finish(x["dec"], {}, 2284, 2260)
r, ok, okp, n = Render(w, t), 0, 0, 0
r.many([r.P0] * 2)
J = []
while len(J) < int(sys.argv[2]):
    cam, last = H.presses(rng, HEAD + 2, 2286, rng.randint(0, 9), (4, 2, 1, 1, 2)), rng.randint(2262, 2288)
    if "pulse" in sys.argv:
        cam = H.pulses(rng, cam, HEAD + 2, last - 2, rng.randint(1, 3))
    cam = {k: v for k, v in cam.items() if k < last}
    w.head()
    for q in range(HEAD + 1, last):
        w.go(q, cam.get(q, 0))
    J.append((last, cam, w.plain.read(LK + 0x0C, 12)))
ds = [H.pic(bytes(640 * H.ROW0) + s + bytes(L.FBN)) for s in r.many([x[2] for x in J])]      # draw all first: a real play overwrites the template
for (last, cam, P), d in zip(J, ds):
    UP, t = max(last, 2278), None
    while not t:
        x = w.trunk(last, cam, rng, UP)
        if x:
            same, s = w.plain.read(LK + 0x0C, 12) == P, w.g.t.save()
            t = w.finish(x["dec"], H.presses(rng, UP + 1, FAR, 2, (4, 8)), UP, last)
    m = w.m
    m.load(s[0])
    m.movie(w.inputs(t) + [R] * 300)
    while m.vi < 4993:
        m.frame()
    p = H.pic(m.rdram(L.FB1, L.FBN))
    n, ok, okp = n + 1, ok + (p == d), okp + same
    print(last, d, p, "camera same", same, flush=True)
print("RESULT head", H.TAG, "camera same", okp, "picture same", ok, "of", n)
