import collections, glob, json
import fast_lib as L
c = collections.Counter(); R = {}
for g in glob.glob("runs/rf/fplaces.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l); hs = j["hits"]; k = (j["pic"], j["fam"][:18]); R[k] = sorted({(h[0][-4:], h[2], h[3]) for h in hs})[:4]; c[k] += 1
for k, n in c.most_common(60): print(k, n, R[k])