"""S-07 setup: first long read, list end and first write outside the audio heap of all plays of this review. python verify/sh_review_ends.py"""
import collections
import json
import pathlib
D = pathlib.Path(__file__).resolve().parents[1] / "runs/sh_review"
c, pics, ends = collections.Counter(), set(), []
for f in sorted(D.glob("rate_*.txt")):
    r = json.loads(open(f).read().split("RESULT ", 1)[1].splitlines()[0])
    head = f.stem.split("_")[2]
    at_once = r["alive"] and not any(s[1] > 100 for s in r["stops"])
    c[head, "plays"] += 1
    c[head, "goes on at once"] += at_once
    c[head, "goes on later"] += r["alive"] and not at_once
    c[head, "long read at 4994"] += r["derail"] == 4994
    c[head, "no long read"] += r["derail"] is None
    c["save flags changed"] += r["flagword"] != "00000000"
    if r["derail"]:
        pics.add(r["pic"])
        ends.append((r["tasks"][0]["first"][1], r["tasks"][0]["w"][:1], at_once))
        c["first task writes outside the audio heap"] += bool(r["tasks"][0]["w"])
for k, v in sorted(c.items(), key=str):
    print(k, v)
print("pictures", len(pics), "of", len(ends))
for e in sorted(ends):
    print("  ", e)
