import json, collections, glob
j = json.load(open("runs/cs/can.json")); C, root = j["can"], j["root"]
for p in sorted(C, key=lambda p: root[p]):
    print(p, "root", root[p], {k[:4]: {e: f"{f[0]}/{f[1]}" for e, f in v.items()} for k, v in C[p].items()})
n = collections.Counter()
for g in glob.glob("runs/rf/cams.*.jsonl") + glob.glob("runs/rf/multi.*.jsonl"):
    for l in open(g):
        q = json.loads(l); n[q["pic"], q["fam"][:22]] += 1
print(n)