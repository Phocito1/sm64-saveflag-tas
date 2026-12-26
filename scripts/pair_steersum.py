import glob, json, collections, re
t = 0
for g in glob.glob(r"C:\data\N64\runs\pair\farm.*.log"):
    v = [int(x) for x in re.findall(r"^(\d+) \{'plans'", open(g).read(), re.M)]; t += max(v or [0])
print("farm worker seconds (last progress lines)", t)
n = collections.Counter(); H = {}; tm = 0
for g in sorted(glob.glob(r"C:\data\N64\runs\pair\steer.*.log")):
    last = None
    for l in open(g):
        i = l.find("{'variants'")
        if i > 0: last = eval(l[i:l.index("}", i) + 1]); s = int(l.split()[0]) if l[0].isdigit() else s
    if last: n.update(last); tm += s
print("steer", dict(n), "worker seconds", tm)
for g in glob.glob(r"C:\data\N64\runs\pair\steer.*.jsonl"):
    for l in open(g):
        q = json.loads(l)
        if q.get("HIT"): H.setdefault((q["pic"], q["end"], q["flags"], str([w for w in q["wr"] if w[3]][:2]), q["timer"]), []).append((g[-9:-6], q["early"], q["lateholds"], q["kick"], q["late"]))
for k, v in H.items(): print(len(v), k, v[:3])
