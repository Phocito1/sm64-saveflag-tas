"""S-19: which presses change the later derailed tasks?  python scripts/sr_rtry.py"""
import collections, glob, json
A = collections.defaultdict(collections.Counter); C = collections.defaultdict(collections.Counter); n = 0
for g in glob.glob("runs/sr/rtry.*.jsonl"):
    for l in open(g):
        if not l.endswith("\n"): continue
        j = json.loads(l); n += 1; o = tuple((x[0][-5:], x[1], x[2]) for x in (j["odd"] or [])[:3]); A[j["pic"], j["d"], j["end"], j["byte"]][str(o) + (" LIVE" if j["live"] else "")] += 1
        if len(j["ch"]) == 1: C[j["pic"], j["d"], str(o)][str(j["ch"][0])] += 1
print("plays", n)
for k, v in A.items(): print(k, v.most_common(12))
for k, v in C.items(): print("single", k, sorted(v)[:40])
