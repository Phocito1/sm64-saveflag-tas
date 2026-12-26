"""Recount of the S-13 logs. python verify/dz_recount13.py"""
import json, glob, collections, pathlib
D = pathlib.Path("runs/de"); C = collections.Counter
for n in ("rate8.jsonl", "s07m.jsonl"):
    r = [json.loads(l) for l in open(D / n)]; print(n, len(r), "keys", list(r[0])[:14]); 
    for k in r[0]:
        c = C(str(x.get(k))[:40] for x in r)
        if len(c) < 9: print("   ", k, dict(c))
rows = set(); tot = 0; per = C(); fit = 0; keys = None
for g in glob.glob(str(D / "near578.*.jsonl")):
    for l in open(g):
        j = json.loads(l); keys = keys or (g, j); tot += 1
print("near578 lines", tot, "example", str(keys)[:500])
print("files", collections.Counter(p.name.split(".")[0] for p in D.iterdir()).most_common(40))
