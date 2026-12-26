"""N-08: strict count of the far trials.   python scripts/ext_count.py [glob]    -> table on stdout
ext_hop.py reads the position once before its first own input acts, so for it only trials with 2 or more far polls count here.
"""
import collections, glob, json, sys
from cor_lib import RUNS
C = collections.defaultdict(collections.Counter); bad = 0
for f in glob.glob(str(RUNS.parent / "ext" / (sys.argv[1] if len(sys.argv) > 1 else "fuzz_*.jsonl"))):
    for l in open(f):
        try: r = json.loads(l)
        except ValueError: bad += 1; continue
        hop = "tail" in r; far = r["far"] > 32767 and r["farpolls"] >= (2 if hop else 1)
        for k in ("all", ("hop " if hop else "fuzz ") + "total", r["st"], ("hop " if hop else "fuzz ") + "kind " + r["kind"]):
            c = C[k]; c["trials"] += 1; c["far"] += far; c["far 5+ polls"] += far and r["farpolls"] >= 5
            c["2+ cells"] += r["cells"] > 1; c["stopped"] += r["stuck"]; c["far polls"] += r["farpolls"]; c["polls"] += r["polls"]
            c["max far"] = max(c["max far"], r["far"] if r["far"] < 1e12 else 0); c["no floor polls"] += r["nofloor"]
for k in sorted(C): print(f"{k:22s} share far {100 * C[k]['far'] / C[k]['trials']:5.1f} %  ", dict(C[k]))
print("broken lines", bad)
