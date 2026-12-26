"""Table of stale pointer loads: python scripts/cor_stale_report.py <glob>"""
import collections, glob, json, re, sys
from cor_lib import RUNS
seen = collections.OrderedDict(); n = 0
for f in sorted(glob.glob(str(RUNS / sys.argv[1]))):
    for l in open(f):
        r = json.loads(l); n += 1
        for e in r["ev"]:
            k = (e["pc"].split("+")[0], re.sub(r"^object \d+", "object N", e["to"]))
            seen.setdefault(k, [0, set(), e]); seen[k][0] += 1; seen[k][1].add(r["state"])
print("windows", n)
for k, (c, st, e) in seen.items(): print(c, *k, "|", e["pc"], "<-", e["ra"], "| states", sorted(st)[:5])
