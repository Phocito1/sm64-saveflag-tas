"""S-04: distinct outcomes of aw_ga.py logs. python scripts/aw_gasum.py runs/aw/ga"""
import collections
import glob
import json
import sys
c, how, al, n = collections.Counter(), collections.Counter(), {}, 0
for g in glob.glob(sys.argv[1] + ".*.jsonl"):
    for l in open(g):
        if not l.endswith("\n"):
            continue
        r = json.loads(l)
        n += 1
        b = r["second"] or {}
        k = (r["flags"], (b.get("read") or ["-"])[0], b.get("hot", "-"), b.get("why", "none"), str((b.get("read") or [])[1:3]))
        c[k] += 1
        how["+".join(sorted(set(r["how"])))] += 1
        if r["alive"] is not None:
            al[k] = max(al.get(k, 0), r["alive"])
print("tries that kept the write", n, "distinct", len(c), "slots", len({k[1] for k in c}), "echoes", len({k[2] for k in c}), "with door bit", sum(1 for k in c if int(k[0], 16) & 0xA0))
print("edits", dict(how))
for k, v in sorted(c.items(), key=lambda x: (-al.get(x[0], -1), x[0][3], -x[1])):
    print("  ", v, *k, "game frames after", al.get(k))
