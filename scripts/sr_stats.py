"""S-19: read only summary of the cs steering logs: alive share of key hits, RSP states and list ends in cm (runs/cs/hits.*, joint/cm0.*).  python scripts/sr_stats.py"""
import collections, glob, json
A, B = collections.Counter(), collections.defaultdict(collections.Counter)
for g in glob.glob("runs/cs/hits.*.jsonl"):
    for l in open(g):
        j = json.loads(l)
        for s, v in j.items():
            if isinstance(v, dict) and "alive" in v and v.get("changed"):
                A[s, v["alive"]] += 1; B[j["st"], j["end"]][v["alive"]] += 1
print("changed and alive per setting", sorted(A.items()))
for k, v in sorted(B.items(), key=lambda x: -sum(x[1].values()))[:30]: print(k, dict(v))
S, X, SX, D = collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(set); n = 0
for g in glob.glob("runs/cs/joint/cm0.*.jsonl"):
    for l in open(g):
        j = json.loads(l)
        for e, k, p in j["s"]:
            n += 1; b = int(e > 0x1D4000); S[k, b] += 1; X[e] += 1; SX[k, e] += 1; D[k, e].add(j.get("d", 0))
print("sounds", n, "states", len(S), "ends", len(X), "pairs", len(SX))
print("states", [(k[0][:6], k[1], v) for k, v in S.most_common(25)])
print("ends", [(hex(k), v) for k, v in X.most_common(40)])
print("pairs", [(k[0][:6], hex(k[1]), v, len(D[k])) for k, v in SX.most_common(40)])
c = sum(v for _, v in SX.most_common(200)); print("top 200 pairs cover", c / n)
