import collections, glob, json
c = collections.Counter()
for g in glob.glob("runs/ss/hits.*.jsonl"):
    for l in open(g):
        if not l.endswith("\n"): continue
        j = json.loads(l)
        if j["mode"] != "ii8": continue
        cpu = j.get("cpu"); w = j["writes"][0]
        c[j["pic"], "cpu sees it" if cpu and any(cpu) else "cpu never sees it" if cpu is not None else "no cpu field"] += 1
for a, b in sorted(c.items()): print(a, b)
d = collections.Counter()
for g in sorted(glob.glob("runs/ss/cache.*.jsonl")):
    for l in open(g): j = json.loads(l); d["n"] += 1; d["dirty"] += bool(j["dirty"]); k = j["cpu"] is not None and j["alive"]; d["alive"] += j["alive"]; d["alive dirty"] += j["alive"] and bool(j["dirty"]); z = j["want"]; d["want 0"] += z == 0; d["want nonzero"] += z != 0; d["want nonzero dirty"] += z != 0 and bool(j["dirty"]); d["at", min(j["at"] // 10, 9999)] += 1
print(d)
import re
for p in ("scripts/ss_cache.py",): print(open(p).read()[:4300])
