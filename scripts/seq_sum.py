"""Short summary of seq_explore.py logs:  python scripts/seq_sum.py runs/seq/ex1_*.jsonl"""
import collections
import glob
import json
import sys

n, done, win, faults, ctl = 0, 0, [], collections.defaultdict(list), []
for pat in sys.argv[1:]:
    for f in sorted(glob.glob(pat)):
        last = 0
        for line in open(f):
            r = json.loads(line)
            if "window" in r:
                win.append(r["window"])
                last = r["done"]
                continue
            if "end" in r:
                continue
            tag = f"p{r['p']} i{r['i']} {r['kind']}"
            if r["kind"] == "ctl":
                ctl.append((r["p"], bool(r["new"])))
            for k, v in r["new"].items():
                if k == "FAULT":
                    faults[v.split("|")[0].strip()].append(tag + " " + v.split("|")[1].strip()[:200])
                else:
                    print(k, tag, v[:330])
        done += last
print("windows", sorted(win), "trials", done, "controls", len(ctl), "controls with anything new", [p for p, b in ctl if b])
for k, v in faults.items():
    print(len(v), k)
    for x in v[:4]:
        print("     ", x)
