"""Summarise fuzz logs: python scripts/cor_report.py <file glob> [kinds]   (default kinds: all but C)."""
import collections, glob, json, re, sys
from cor_lib import RUNS
kinds = sys.argv[2] if len(sys.argv) > 2 else "NWTSRJLX"
tot = collections.Counter(); seen = collections.OrderedDict(); w = {}; hangs = []; mx = [0, 0]
for f in sorted(glob.glob(str(RUNS / sys.argv[1]))):
    for l in open(f):
        r = json.loads(l); tot["trials"] += 1; tot["hang"] += r["hang"]; tot["polls"] += r["polls"]
        if r["hang"]: hangs.append((f[-20:], r["n"], r["state"], r["kind"], r["forced"], r["level"]))
        mx = [max(mx[0], r["far"]), max(mx[1], r["fast"])]
        ks = set(e["kind"] for e in r["ev"]) & set(kinds)
        for k in ks: tot["trials with " + k] += 1
        for k, v in r["watch"].items():
            if v[1] > -10**11:
                o = w.setdefault(k, [v[0], v[1]]); o[0] = min(o[0], v[0]); o[1] = max(o[1], v[1])
        for e in r["ev"]:
            if e["kind"] not in kinds: continue
            to = re.sub(r"^object \d+", "object N", e["to"]); fn = e["pc"].split("+")[0]
            if e["kind"] in "LS": to = to.split(" +")[0]
            if e["kind"] in "RW": to = e["addr"][:2]
            k = (e["kind"], fn, to)
            if k not in seen: seen[k] = [0, e, f"{f.split('_')[-2]}#{r['n']} st{r['state']} {r['kind']} lv{r['level']} {r['forced']}"]
            seen[k][0] += 1
print(dict(tot)); print("max pos", mx[0], "max speed", mx[1]); print(w); print("hangs", hangs[:20])
for k, (n, e, t) in sorted(seen.items(), key=lambda x: "WTXJSRNL".index(x[0][0]) if x[0][0] in "WTXJSRNL" else 9):
    print(n, *k, "|", e["pc"], "<-", e["ra"], e["addr"], e["val"], "|", t)
