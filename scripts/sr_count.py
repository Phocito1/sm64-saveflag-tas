"""S-19: numbers for the page, counted from the logs.  python scripts/sr_count.py"""
import collections, glob, json, re
n = 0
for g in glob.glob("runs/sr/joint/cm0.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): n += len(json.loads(l)["s"])
print("sounds steered", n)
C = collections.Counter();
for g in glob.glob("runs/sr/cases.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): C[json.loads(l)["case"]] += 1
print("cases", dict(C), sum(C.values()))
H = {}; tot = 0
for g in sorted(glob.glob("runs/sr/hits.*.jsonl")):
    for i, l in enumerate(open(g)):
        if l.endswith("\n"): j = json.loads(l); tot += 1; H.setdefault((j["pic"], j["plan"]["plan"]["d"], "".join(j["tail"])), []).append((g, i, j))
print("played", tot, "different inputs", len(H))
F = collections.defaultdict(lambda: collections.Counter()); W = collections.Counter()
for (p, d, _), v in H.items():
    j = v[0][2]; w = bool(j["cm0"]) and any(b[1] for b in j["cm0"]["byte"]); W["wrote" if w else "no byte"] += 1; F[p, j["end"], d][len(j["good"])] += 1
print(dict(W), "live in cm0", sum(bool(v[0][2]["good"]) for v in H.values()), "of", len(H))
for k, v in sorted(F.items()): print(k, "good phases -> inputs", dict(sorted(v.items())))
pic = ev = 0
for g in glob.glob("runs/sr/log/guide*.log"):
    L = [l for l in open(g) if re.match(r"\d+ \{", l)]
    if L: m = eval(re.match(r"\d+ (\{.*?\})", L[-1])[1]); pic += m.get("pictures", 0); ev += m.get("eval", 0); C["M"] += m.get("M", 0); C["Mnear"] += m.get("M < 0x80", 0)
print("guides", len(glob.glob("runs/sr/log/guide*.log")), "pictures", pic, "evaluations", ev, "M-fitting writes", C["M"], "of these within 0x80", C["Mnear"])
P = set(); Q = collections.Counter()
for g in glob.glob("runs/sr/places.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): j = json.loads(l); P.add(j["P"]); Q[j["pic"]] += 1
print("places", len(P), dict(Q))
r = [json.loads(l) for l in open("runs/sr/rtry.3.jsonl")] if glob.glob("runs/sr/rtry.3.jsonl") else []
r = [json.loads(l) for g in glob.glob("runs/sr/rtry.*.jsonl") for l in open(g) if l.endswith("\n")]; print("repair plays", len(r), "live", sum(x["live"] for x in r))
s = [json.loads(l) for l in open("runs/sr/rstab.jsonl")]; print("hits with first end in 12 phases", len(s), sorted(collections.Counter(x["same"] for x in s).items()))
for f in sorted(glob.glob("runs/sr/full/*.txt")):
    T = open(f).read().splitlines(); lv = next((l for l in T if "level -> 25" in l), None); li = next((l for l in T if "LAST INPUT" in l), "-"); print(f[13:], "END" if T[-1].endswith("END") else "unfinished", "level25", lv.split(" level")[0] if lv else "never", "last input", li.split(" level")[0], "stop" if any("STOP" in l for l in T) else "")
