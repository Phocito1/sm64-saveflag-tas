"""S-18 test 12: shares of the list ends in cm0 (cs family) and the places the S-19 guides have so far (read only).  python scripts/sv_t12.py"""
import collections, glob, json
from sv_lib import *
S, X, J = cmsounds(); N = sum(X.values()); print("sounds", N, "ends", len(X)); print([(hex(e)[-4:], round(v / N, 4)) for e, v in X.most_common(60)]); c = 0
for i, (e, v) in enumerate(X.most_common()):
    c += v
    if i + 1 in (5, 10, 20, 30, 40, 60, 80): print(i + 1, "ends cover", round(c / N, 3))
P = {}
for g in glob.glob("runs/sr/places.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): j = json.loads(l); P[j["pic"], j["t"]] = j
print("places", len(P))
for (p, t), j in sorted(P.items(), key=lambda q: -q[1]["pot"])[:20]: h = collections.Counter(x[0][-4:] for x in j["hits"]); print(p, t, "pot", round(j["pot"], 5), dict(h), "P(end) sum", round(sum(X[0x1D0000 + int(e, 16)] for e in h) / N, 4), j["r0"], j["cam"])
