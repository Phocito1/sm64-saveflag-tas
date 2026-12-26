"""S-19: how do the list ends of one variant depend on the late C-down pattern?  python scripts/sr_ends.py"""
import collections, glob, json, statistics
V = []
for g in glob.glob("runs/cs/joint/cm0.*.jsonl") + glob.glob("runs/sr/joint/cm0.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): V.append(json.loads(l))
print("variants", len(V), "sounds", sum(len(v["s"]) for v in V))
P = collections.defaultdict(list)
for v in V:
    d = {tuple(p): e for e, k, p in v["s"]}
    for p in d:
        for q in d:
            if p < q: P[p, q].append(d[q] - d[p])
for k, x in sorted(P.items(), key=lambda t: -len(t[1]))[:25]: print(k, len(x), collections.Counter(x).most_common(5))
F = collections.defaultdict(collections.Counter)
for v in V:
    for e, k, p in v["s"]: F[tuple(p)][e] += 1
for p, c in sorted(F.items(), key=lambda t: -sum(t[1].values()))[:12]: print(p, sum(c.values()), len(c), [(hex(e)[-4:], n) for e, n in c.most_common(6)])
print("spread of ends within a variant", [(len(v["s"]), len({e for e, *_ in v["s"]}), hex(min(e for e, *_ in v["s"]))[-4:], hex(max(e for e, *_ in v["s"]))[-4:]) for v in V[-12:]])
T = range(0x1D2100, 0x1D2180, 8); print("near 2138", [(hex(e)[-4:], sum(c[e] for c in F.values())) for e in T]); print("variants with an end in 2120-2150", [(v["d"], v["cu"], v["r0"], [(hex(e)[-4:], p) for e, k, p in v["s"] if 0x1D2120 <= e <= 0x1D2150]) for v in V if "d" in v and any(0x1D2120 <= e <= 0x1D2150 for e, *_ in v["s"])][:20])
