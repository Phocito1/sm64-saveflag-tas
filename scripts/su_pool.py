"""S-05 part 2, offline: when does the second far step come in the known plans?  leg 1 = p + 10 + n1, leg 2 = leg 1 + n2 + 1 (movie polls).   python scripts/su_pool.py"""
import collections
import glob
import json
import su_patch
from mov_vc_solve import START, walk

best, n = collections.Counter(), collections.Counter()
first = {}
for f in glob.glob(str(su_patch.ROOT / "runs/fast/plans.*.jsonl")):
    for l in open(f):
        for q in json.loads(l)["plans"]:
            p1, steps, how = walk(START, q["v"], q["yaw1"], True, -830)
            leg2 = q["p"] + 10 + q["n1"] + q["n2"] + 1
            k = (q["p"], steps, leg2 + (0 if q["xs"][1] <= -79900 else 1))
            n[k] += 1
            first.setdefault(k, q)
t = sorted(n.items(), key=lambda q: q[0][2])
print("(p, quarter steps of leg 1, poll of the first camera-space x beyond -79900): plans")
for k, c in t[:40]:
    print(k, c, "v", round(first[k]["v"]), "yaw", first[k]["yaw1"], first[k]["yaw2"], "xs", first[k]["xs"])
print("all", sum(n.values()), "per p", collections.Counter(k[0] for k in n.elements()))
