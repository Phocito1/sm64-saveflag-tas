"""S-04: summary of aw_search.py logs. python scripts/aw_sum.py <prefix> ..."""
import collections
import glob
import json
import sys
for pre in sys.argv[1:]:
    c, ex, n = collections.Counter(), {}, 0
    for g in glob.glob(pre + ".*.jsonl"):
        for l in open(g):
            r = json.loads(l)
            n += 1
            b = r["second"]
            k = (r["flags"], b["hot"] if b else "-", b["why"] if b else "no second derail", b["read"][1] if b and len(b["read"]) > 1 else "-", str([w[0] for w in b["w"][:3]]) if b else "-", (r["alive"] or 0) > 80)
            c[k] += 1
            ex.setdefault(k, r["set"])
            if len(str(r["set"])) < len(str(ex[k])):
                ex[k] = r["set"]
    print(pre, "door-bit tries", n, "distinct", len(c))
    for k, v in sorted(c.items(), key=lambda x: (-x[0][5], x[0][2], -x[1])):
        print("  ", v, *k, ex[k])
