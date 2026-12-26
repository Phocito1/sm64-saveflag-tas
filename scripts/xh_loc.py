"""S-08: score of pictures around the best places in camera space. TOOLING (RAM writes, L2)."""
import glob, json, random, re, struct, sys
import numpy as np
import xh_lib as H
from xh_lib import L, D, HEAD, RB
from xh_render import Render, LK
src = open("scripts/xh_fast.py").read()
i = src.index("BITS ="); exec(src[i:src.index("pop, G", i)].replace('poolf = open(D / f"pool.{H.TAG}.{seed}.jsonl", "a")', "")); i = src.index("def score"); exec(src[i:src.index("pooled = [0]", i)])
rng, w, t = random.Random(1), H.Exit(), None
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284); t = x and w.finish(x["dec"], {}, 2284, 2260)
pool = []
for g in glob.glob(str(D / "pool.*.jsonl")):
    pool += [(json.loads(l), g.split(".")[-3][-1]) for l in open(g) if l.endswith("\n")]
pool = [p for p in pool if p[1] == H.TAG]; pool.sort(key=lambda p: -p[0][0])
had, B = set(), []
for (g, r0, c), h in pool:
    if g in had: continue
    had.add(g); c = {int(a): b for a, b in c.items()}
    w.head()
    for q in range(HEAD + 1, r0): w.go(q, c.get(q, 0))
    B.append((g, r0, struct.unpack(">3f", w.plain.read(LK + 0xC, 12))))
    if len(B) >= 10: break
r = Render(w, t); r.many([r.P0] * 2)
sc = lambda Ps: [score(s[640 * 4:640 * 16]) for s in r.many([struct.pack(">3f", *p) for p in Ps])]
for g, r0, P in B:
    print(g, r0, [round(v, 1) for v in P], "again %.3f" % sc([P])[0], {R0: round(float(np.mean(sc([[v + rng.uniform(-R0, R0) for v in P] for _ in range(30)]))), 4) for R0 in (.5, 2, 6, 20, 60)}, flush=True)
