"""S-08: totals of the searches from the logs and data files (read only)."""
import collections, glob, json, os, re
T = collections.defaultdict(collections.Counter)
for g in glob.glob("runs/xh/log/*.log"):
    n = os.path.basename(g); s = int(n[:-4].split("_")[-1]) if n[0] in "fhn" else 0
    if not s: continue
    kind = "hot" if n.startswith("hot") else "before the fix (wrong walk)" if s < 3000 else "random, no R pulses" if s < 8000 else "random with R pulses"
    last = None
    for l in open(g):
        m = re.search(r"'pictures': (\d+)", l); c = re.search(r"'cells': (\d+)", l); o = re.search(r"'old or empty': (\d+)", l)
        if m: last = int(m[1]), int(c[1]) if c else 0, int(o[1]) if o else 0
    if last:
        T[kind]["processes"] += 1
        for k, v in zip(("pictures", "cells", "old"), last): T[kind][k] += v
seedkind = lambda s: "hot" if s >= 11000 else "random, no R pulses" if s < 8000 else "random with R pulses"
P = collections.defaultdict(dict)
for g in glob.glob("runs/xh/fplaces.*.jsonl"):
    s = int(g.split(".")[-2])
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l); P[seedkind(s) if j.get("kind") != "random" else "random with R pulses"][j["pic"]] = j
for k, v in T.items(): print(k, dict(v))
A = {}
for k, v in P.items():
    A.update(v)
    print(k, "places", len(v), "flag words", len({h[1] for j in v.values() for h in j["hits"]}), "drained", sum(any(int(h[1], 16) & 0x200 for h in j["hits"]) for j in v.values()), "under 50", sum(any(h[2] < 50 for h in j["hits"]) for j in v.values()), "both", sum(any(h[2] < 50 and int(h[1], 16) & 0x200 for h in j["hits"]) for j in v.values()))
print("all places", len(A), "words", len({h[1] for j in A.values() for h in j["hits"]}))
print("fewest stars, drained", sorted({(h[2], h[1], h[0]) for j in A.values() for h in j["hits"] if int(h[1], 16) & 0x200})[:8]); print("fewest stars", sorted({(h[2], h[1], h[0]) for j in A.values() for h in j["hits"]})[:6])
c = collections.Counter()
for g in glob.glob("runs/xh/st.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): j = json.loads(l); c["sounds"] += j["sounds"]; c["normal"] += len(j["ends"]); c["hits"] += j["hits"]
print("steering", dict(c))
