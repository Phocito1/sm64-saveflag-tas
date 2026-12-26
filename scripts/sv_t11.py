"""S-18 test 11: how often does a derailed play go on living in cm when the FIRST derailed task wrote something harmless or useful? Counts from the stored hits of the cs track (runs/cs/hits.*.jsonl).  python scripts/sv_t11.py"""
import collections, glob, json, os
n = collections.Counter(); T = collections.Counter(); ex = []
for g in glob.glob("runs/cs/hits*.jsonl"):
    for l in open(g):
        try: j = json.loads(l)
        except ValueError: continue
        for s, q in j.items():
            if isinstance(q, dict) and "alive" in q:
                n[s[:2], bool(q["changed"]), q["alive"]] += 1; T[len(q.get("wr", [])), q["alive"]] += 1
                if len(ex) < 6: ex.append((g, s, q))
print("model, flags changed, alive:"); [print(k, v) for k, v in sorted(n.items(), key=str)]
print("number of odd writes, alive:", sorted(T.items()))
for e in ex: print(e)
