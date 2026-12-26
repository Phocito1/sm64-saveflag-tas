"""S-14: summary of runs/co/cover*.jsonl: per input the share of sound phases that work; per phase the inputs that work; the smallest set that covers the most phases.
    python scripts/co_coversum.py [file=cover.jsonl]"""
import collections, json, pathlib, sys
f = pathlib.Path("runs/co") / (sys.argv[1] if len(sys.argv) > 1 else "cover.jsonl")
R = [json.loads(l) for l in open(f)]
by = collections.defaultdict(dict)
for r in R: by[r["name"]][r["k"]] = r
ks = sorted({r["k"] for r in R})
print(f, len(R), "plays", len(by), "inputs", len(ks), "phases", ks)
print("glitch", sum(r["derail"] is not None for r in R), "alive", sum(r["alive"] for r in R), "usable (key bit and alive)", sum(r["usable"] for r in R), "same flags as searched", sum(r["route"] for r in R))
for n, d in sorted(by.items(), key=lambda x: -sum(r["usable"] for r in x[1].values())):
    print(f"{n:9} usable {sum(r['usable'] for r in d.values()):2}/{len(d):2} key bits but stops {sum(bool(int(r['flags'],16) & 0xA0) and not r['alive'] for r in d.values()):2}", "phases", [k for k in sorted(d) if d[k]["usable"]], dict(collections.Counter(r["flags"] for r in d.values() if r["usable"])))
print("per phase:", {k: sum(d[k]["usable"] for d in by.values() if k in d) for k in ks})
left, pick = set(ks), []
while left:
    n, d = max(by.items(), key=lambda x: sum(1 for k in left if k in x[1] and x[1][k]["usable"]))
    g = {k for k in left if k in d and d[k]["usable"]}
    if not g: break
    pick.append((n, sorted(g))); left -= g
print("cover:", pick, "never:", sorted(left))
print("list ends:", collections.Counter((r["derail"][2] if r["derail"] else None) for r in R).most_common(14))
print("list ends of usable:", collections.Counter(r["derail"][2] for r in R if r["usable"]).most_common(14))
print("task 2 rows:", collections.Counter(str([t[2] for t in r["tasks"]]) for r in R).most_common(6))
