"""S-13: shapes and places of the writes of derailed tasks in ii8 (reads S-11's logs, no emulator)."""
import json, glob, collections
R = r"C:\data\N64\runs\ss"
c, n, ad, tk = collections.Counter(), 0, collections.defaultdict(collections.Counter), collections.Counter()
rows = []
for g in glob.glob(R + r"\surv.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): rows.append(json.loads(l))
for j in rows:
    n += 1; tk[len(j["odd"]) + 1, j["alive"]] += 1
    for a, ln, cnt, t in j["writes"]:
        c[t, ln, cnt] += 1; ad[t, ln, cnt][a] += 1
print("plays", n, "derailed tasks, alive:", dict(tk))
for k, v in c.most_common(25): print(v, "task", k[0], "bytes", k[1], "rows-1", k[2], "addresses", len(ad[k]), ad[k].most_common(4))
