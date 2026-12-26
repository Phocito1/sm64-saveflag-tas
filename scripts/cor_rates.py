import json, glob, collections
from cor_lib import RUNS
t = collections.Counter(); hs = collections.Counter(); ex = {}
for f in sorted(glob.glob(str(RUNS / "fuzz_*.jsonl"))):
    for l in open(f):
        r = json.loads(l); k = "forced" if r["forced"] else "input"
        t[k] += 1; t[k + " polls"] += r["polls"]; t[k + " hang"] += r["hang"]
        t[k + " far>32767"] += r["far"] > 32767; t[k + " fast>1000"] += r["fast"] > 1000
        for s in set(e["kind"] for e in r["ev"]): t[k + " trials with " + s] += 1
        if r["hang"] and not r["forced"]: hs[(f[-14:], r["state"], r["level"])] += 1; ex[(f[-14:], r["state"], r["level"])] = (r["n"], r["polls"], r["far"], r["fast"])
for k in sorted(t): print(k, t[k])
for k in hs: print(k, hs[k], ex[k])
