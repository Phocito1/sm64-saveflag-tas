"""S-04: take the 'goes on' inputs of aw_after.py and write one json per distinct input, the simplest first.  python scripts/aw_good.py runs/aw/af runs/aw/good"""
import collections
import glob
import json
import sys
seen, rows = set(), []
for g in sorted(glob.glob(sys.argv[1] + ".*.jsonl")):
    for i, l in enumerate(open(g)):
        r = json.loads(l) if l.endswith("\n") else {}
        if r.get("good") and tuple(r["tail"]) not in seen:
            seen.add(tuple(r["tail"]))
            aft = r["tail"][59:]
            rows.append((sum(1 for v in aft if v != "00100000"), r["worst"], f"{g}:{i}", r))
rows.sort(key=lambda x: x[:3])
print("good inputs", len(rows), collections.Counter("/".join(r["cand"]) for *_, r in rows))
for k, (n, w, s, r) in enumerate(rows[:12]):
    json.dump(dict(tail=r["tail"], source=s, cand=r["cand"], state_result={q: r[q] for q in ("frames", "worst", "flags", "bad", "vi", "level")}), open(f"{sys.argv[2]}_{k}.json", "w"))
    print(k, s, "extra entries", n, "worst", w, r["flags"], "level", r["level"], "bad", r["bad"], "polls from 2308", r["tail"][58:])
