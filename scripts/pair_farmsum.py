import json, glob, collections
pics = set(); n = collections.Counter(); outc = set(); pl = {}
for g in glob.glob(r"C:\data\N64\runs\pair\farm.*.jsonl"):
    for l in open(g):
        try: q = json.loads(l)
        except Exception: continue
        if "PLACE" in q:
            for x in q["PLACE"]: pl[q["pic"], x[0], x[1]] = 1
        elif "pic" in q: n["new picture lines"] += 1; pics.add(q["pic"]); outc.add((q["end"], str(q["wr"][:3])))
        elif "HIT" in q: n["save block changed"] += 1; n["aimed"] += bool(q["HIT"])
        elif "steered" in q: n["steered"] += 1; n["steer derails"] += sum(q["ends"].values())
print("farm", dict(n), "distinct pictures", len(pics), "outcomes of new pictures", len(outc), "places", list(pl))
last = {}
for g in glob.glob(r"C:\data\N64\runs\pair\farm.*.log"):
    for l in open(g):
        i = l.find("{'plans'")
        if i > 0: last[g[-7:-4]] = eval(l[i:l.index("}", i) + 1])
t = collections.Counter()
for v in last.values(): t.update(v)
print("last progress lines summed", len(last), dict(t))
