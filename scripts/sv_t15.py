"""S-18 test 15: in the cs hits, how often do the other phases give the same list end and RSP state as cm0, by idle delay d?  python scripts/sv_t15.py"""
import collections, glob, json
A = collections.defaultdict(collections.Counter); V = collections.defaultdict(set); P = collections.defaultdict(collections.Counter)
for g in glob.glob("runs/cs/hits*.jsonl") + glob.glob("runs/sr/hits*.jsonl") + glob.glob("runs/sv/hits*.jsonl"):
    for l in open(g):
        try: j = json.loads(l)
        except ValueError: continue
        o = {s: (v and v[0]) for s, v in j.get("other", {}).items()} or {s: (v and v["end"]) for s, v in j.items() if s.startswith("cm") and s != "cm0" and (v is None or isinstance(v, dict))}
        d = j["plan"]["plan"].get("d"); V[d].add(str(j["plan"]) + str(j.get("late")))
        for s, e in o.items():
            if s.startswith("cm"): k = "same" if e == j["end"] else "none" if not e else "other"; A[d][k] += 1; P[s][k] += 1
for d in sorted(A, key=lambda d: -A[d]["same"] / sum(A[d].values())): print("d", d, "sounds", len(V[d]), dict(A[d]))
print({s: dict(c) for s, c in P.items()})
