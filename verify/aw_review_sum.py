"""Skeptic: one line per finished aw_review_play.py log. python verify/aw_review_sum.py [name part ...]"""
import collections
import glob
import json
import sys
want = sys.argv[1:]
c = collections.defaultdict(list)
for p in sorted(glob.glob("runs/aw_review/*.txt")):
    l = [x for x in open(p) if x.startswith("RESULT ")]
    if not l or want and not any(w in p for w in want):
        continue
    r = json.loads(l[0][7:])
    t = [f"{v['vi']}:{v['first'][1]}/n{v['n']}/w{v['w'][:2]}" for _, v in r["tasks"][:3]]
    lv = [(a, vi) for a, b, vi, po in r["levels"] if vi > 700]
    print(r["name"], "derail", r["derail"], "ALIVE" if r["alive"] else f"STOPPED {r['still']}", "stops", [s[1] for s in r["stops"]], "flag", r["flagword"], "sound", r["sound"], "tasks", r["ntasks"], t, "levels", lv, "star", r["star"], "end", r["end_vi"])
    if "s5_rev" in p:
        c["rev"].append(r)
for k, v in c.items():
    d = [r for r in v if r["derail"]]
    a = [r for r in d if r["alive"]]
    print(k, "runs", len(v), "derails", len(d), collections.Counter(r["derail"] for r in d), "survived", len(a), "castle grounds", sorted(next((x[2] for x in r["levels"] if x[0] == 16 and x[2] > 4300), 0) for r in a), "flag changes", sum(int(r["flagword"], 16) != 0 for r in v))

