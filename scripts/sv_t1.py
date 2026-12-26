"""S-18 test 1: what do derailed tasks of the console model write, over real pictures? Counts by shape, and signature classes of the states."""
import collections, sys, time, random
import sv_lib as V
from sv_lib import *
E = evaluator(); S, X, J = cmsounds(); t0 = time.time()
ks = [k for k, _ in S.most_common(60)]; ids = {k: state(E, k) for k in ks}
P = rfpics(); names = sorted(P); print("pictures", len(P), "from", collections.Counter(v[1].get("fam") for v in P.values()), round(time.time() - t0), flush=True)
png(D / "pic_a.png", P[names[0]][0], 150, 210, 3)
probe = [P[k][0] for k in random.Random(1).sample(names, 12)]
import ctypes as C
E.d.fe_sig.restype = C.c_uint64; sg = collections.defaultdict(list)
for k in ks: sg[E.d.fe_sig(ids[k], b"".join(probe), len(probe), 0x1D1C00, 0x1D2100, 0x50, 30000)].append(k)
print("signature classes", len(sg), [(len(v), sum(S[k] for k in v), v[0][:6]) for v in sg.values()], round(time.time() - t0), flush=True)
c, L0, A, n = collections.Counter(), collections.Counter(), collections.Counter(), 0
rng = random.Random(2); cells = list(J); wt = [J[k] for k in cells]
for _ in range(6000):
    k, e = rng.choices(cells, wt)[0]
    if k not in ids: continue
    fb = P[rng.choice(names)][0]; w = task(E, ids[k], fb, e); n += 1; c[len(w), w[0][4] if w else 0] += 1
    for q in w: L0[q[1], q[2]] += 1; A[q[0] >> 20] += 1
print("tasks", n, "writes per task, stop", c.most_common(20)); print("shapes", L0.most_common(25)); print("MB", sorted(A.items())[:12], round(time.time() - t0))
