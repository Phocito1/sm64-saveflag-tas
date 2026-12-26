"""S-03: totals of rob_steer.py logs: tries, right list ends, first writes near the save block.   python scripts/rob_sum.py <prefix> [..]"""
import collections
import glob
import json
import sys
for p in sys.argv[1:]:
    e, o, h, n = collections.Counter(), collections.Counter(), [], 0
    for f in glob.glob(p + ".*.jsonl"):
        for l in open(f):
            if not l.endswith("\n"):
                continue
            q = json.loads(l)
            if "ends" in q:
                n += 1
                e.update(q["ends"])
                for k, v in q["outs"].items():
                    o[k] += v
            elif "HIT" in q:
                h.append(q)
    print(p, "tails", n, "derails", sum(e.values()), "different list ends", len(e), "| end 0x1d1f40:", e["0x1d1f40"], "| changes", len(h), "aimed", sum(bool(q["HIT"]) for q in h))
    print("   outcomes at 0x1d1f40:", {k: v for k, v in o.most_common() if "0x1d1f40" in k})
    print("   first writes 0x207000..0x208000:", {k: v for k, v in o.items() if any(0x207000 <= int(x[0], 16) < 0x208000 for x in json.loads(k)[1:2])})
    for q in h:
        if q["HIT"]:
            print("   AIMED", q["base"], q["late"], q["end"], q["flags"], q["wr"][:4])
