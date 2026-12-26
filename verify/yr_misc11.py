import collections, glob, json, re
n = collections.Counter(); k = 0
for g in glob.glob("runs/ss/log/guide.*.log"):
    b = {}
    for l in open(g):
        m = re.search(r"\{'pictures'.*?\}", l)
        if m: d = eval(m[0]); b = d; 
    if b: k += 1; n["pictures"] += b["pictures"]; n["eval"] += b["eval"]
print("guide logs with counts", k, dict(n))
D = set(); t = 0; P = collections.Counter()
for g in glob.glob("runs/ss/hits.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j["mode"] == "ii8": t += 1; q = (j["pic"], j["end"], j["st"]); D.add(q); P[j["pic"]] += q not in P; 
print("ii8 state hits", t, "distinct (picture, first end, RSP state)", len(D), collections.Counter(a[0] for a in D))
S = collections.Counter()
for g in glob.glob("runs/ss/surv.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l); c = any(int(w[0], 16) <= 0x32D58C < int(w[0], 16) + w[1] * (w[2] + 1) for w in j["writes"])
            if c: S[j["pic"], j["end"], j["odd"][0][1] if j["odd"] else None] += 1
print("byte plays by picture, first and second list end:", len(S)); [print("  ", a, b) for a, b in sorted(S.items(), key=str)]
a = open("runs/ss/full_a.txt").read(); b = open("runs/ss/full_b.txt").read()
print("forced writes in full_a / full_b / none / theend / direct25:", [open("runs/ss/full_%s.txt" % x).read().count("FORCED") for x in ("a", "b", "none", "theend", "direct25")])
print(open("runs/ss/full_direct25.txt").read()[-420:])
