"""Summary of N-08 fuzz logs.   python scripts/ext_report.py <glob> [kinds]      default kinds: all but C"""
import collections, glob, json, re, sys
from cor_lib import RUNS as _r
RUNS = _r.parent / "ext"
kinds = sys.argv[2] if len(sys.argv) > 2 else "WTJXPSRNDLF"
T = collections.Counter(); seen = {}; W = {}; stop = collections.Counter(); by = collections.defaultdict(collections.Counter)
for f in sorted(glob.glob(str(RUNS / sys.argv[1]))):
    for l in open(f):
        r = json.loads(l); far = r["far"] > 32767
        T["trials"] += 1; T["far trials (|x| or |z| > 32767 after the change)"] += far; T["polls"] += r["polls"]; T["polls spent far"] += r["farpolls"]
        T["trials in 2 or more parallel cells"] += r["cells"] > 1; T["trials with speed > 100000"] += r["fast"] > 100000; T["polls without a floor"] += r["nofloor"]
        T["stopped"] += r["stuck"]
        T["distinct input seeds"] += 1
        by[r["st"]].update(trials=1, far=far, stopped=r["stuck"]); by[r["kind"]].update(trials=1, far=far, stopped=r["stuck"])
        for k in set(e["kind"] for e in r["ev"]): T["trials with a new " + k] += 1
        if r["stuck"]: stop[next((e["pc"] + " code " + e["val"] for e in reversed(r["ev"]) if e["kind"] == "X"), "no new exception logged") + f" | level {r['level']}"] += 1
        for k, v in r["watch"].items(): o = W.setdefault(k, list(v)); o[0] = min(o[0], v[0]); o[1] = max(o[1], v[1])
        for e in r["ev"]:
            if e["kind"] not in kinds: continue
            to = re.sub(r"^object \d+", "object N", e["to"]); fn = e["pc"].split("+")[0]
            if e["kind"] in "LS": to = to.split(" +")[0]
            if e["kind"] in "RW": to = e["addr"][:3]
            if e["kind"] == "F": to = ""
            k = (e["kind"], fn, to)
            if k not in seen: seen[k] = [0, e, f"{f.split('_')[-2]}#{f.split('_')[-1][:-6]}:{r['n']} {r['st']} {r['kind']} far {r['far']}"]
            seen[k][0] += 1
for k, v in T.items(): print(f"{v:8d}  {k}")
for k, v in by.items(): print("   ", k, dict(v))
print("watch", W); print("stops", stop.most_common(12))
for k, (n, e, t) in sorted(seen.items(), key=lambda x: ("WTJXPSRNDLF".index(x[0][0]), x[0][1])):
    print(n, *k, "|", e["pc"], "<-", e["ra"], e["addr"], e["val"], "|", t)
