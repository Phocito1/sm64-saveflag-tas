"""S-08: does real input at a place of xh_fast.py give the drawn picture? SEARCH ONLY (L2). python scripts/xh_vplace.py <seed> <plays per place>"""
import glob, json, random, sys
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, R
rng, w = random.Random(int(sys.argv[1])), H.Exit()
for g in glob.glob(str(D / f"fplaces.{H.TAG}.*.jsonl")):
    for l in open(g):
        j, o = json.loads(l), []
        for i in range(int(sys.argv[2])):
            UP = max(j["r0"], 2278)
            x = w.trunk(j["r0"], {int(a): b for a, b in j["cam"].items()}, rng, UP)
            if not x: continue
            s = w.g.t.save()
            t = w.finish(x["dec"], H.presses(rng, UP + 1, FAR, i, (4,) if i % 2 else (4, 8, 1, 2)), UP, j["r0"])
            if not t: o.append("missed"); continue
            m = w.m; m.load(s[0]); m.movie(w.inputs(t) + [R] * 300)
            while m.vi < 4993: m.frame()
            o.append(H.pic(m.rdram(L.FB1, L.FBN)))
        print(j["pic"], "head", j["head"], "r0", j["r0"], "stars", j["hits"][0][2], o, flush=True)
