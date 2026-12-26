"""S-06: list the places. FAST = door open bit 0x80, drained moat, under 50 stars: the only kind that can beat runs/final/saveflag_run_v3_checked.json. python scripts/sh_places.py"""
import collections, glob, json, pathlib
D = pathlib.Path(__file__).resolve().parents[1] / "runs/sh"
P, runs, got = collections.defaultdict(dict), collections.Counter(), collections.defaultdict(list)
for l in open(D / "places.jsonl"):
    j = json.loads(l)
    for h in j["hits"]:
        P[j["picture"]][h[0], h[1]] = h
for g in glob.glob(str(D / "steer.*.jsonl")):
    for l in open(g):
        j = json.loads(l)
        runs[j["pic"], j["why"]] += 1
for g in glob.glob(str(D / "hits.*.jsonl")):
    for l in open(g):
        j = json.loads(l)
        got[j["pic"]].append((j["flags"], j["stars"], str(j["odd"][1:3])[:60], j["alive"]))
for p, hs in P.items():
    c = collections.defaultdict(lambda: [0, 0])
    for e, k, f, st, b, s, x in hs.values():
        v = int(f, 16)
        fast = v & 0x80 and v & 0x200 and st < 50
        c[e, f, st, "FAST" if fast else "door" if v & 0x80 else "key"][0] += s * x
        c[e, f, st, "FAST" if fast else "door" if v & 0x80 else "key"][1] += s
    for k, (a, s) in sorted(c.items(), key=lambda q: -q[1][0])[:4]:
        print(p, *k, "pot %.1e" % a, "state share %.4f" % s, {w: n for (q, w), n in runs.items() if q == p}, "hits", len(got[p]))
print({p: collections.Counter(v).most_common(8) for p, v in got.items()})
