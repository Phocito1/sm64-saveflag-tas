"""S-04: write one input of an aw_ga.py log as a json for pair_freeze.py, ext_review_freeze.py and aw_run.py.
    python scripts/aw_pick.py <prefix> <flags> <slot> <out.json> [echo]"""
import glob
import json
import sys
for g in sorted(glob.glob(sys.argv[1] + ".*.jsonl")):
    for l in open(g):
        r = json.loads(l) if l.endswith("\n") else None
        if r and r["flags"] == sys.argv[2] and (r["second"] or {}).get("read", ["-"])[0] == sys.argv[3] and (len(sys.argv) < 6 or r["second"]["hot"] == sys.argv[5]):
            json.dump(dict(tail=r["tail"], flags=r["flags"], note="S-04 search input, from a save state"), open(sys.argv[4], "w"))
            print("ok", r["second"], r["alive"])
            sys.exit()
print("none")
