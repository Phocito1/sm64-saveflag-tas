"""S-19: summary of the hits of sr_steer.py and of the stability survey sr_stab.py.  python scripts/sr_sum.py"""
import collections, glob, json
H = [(g, i, json.loads(l)) for g in sorted(glob.glob("runs/sr/hits.*.jsonl")) for i, l in enumerate(open(g)) if l.endswith("\n")]
print("offline hits played", len(H), "wrote the byte", sum(bool(j["cm0"]) and any(b[1] for b in j["cm0"]["byte"]) for *_, j in H), "select and alive in cm0", sum(bool(j["good"]) for *_, j in H), "targets", collections.Counter(j["target"] for *_, j in H))
A = collections.defaultdict(collections.Counter); B = collections.defaultdict(collections.Counter)
for g, i, j in H:
    q = j["cm0"]
    if not q: continue
    k = "live" if j["good"] else "dead"; A[(q["odd"] or [["none"]])[0][0], len(q["odd"])][k] += 1; B[j["pic"], j["end"]][k] += 1
print("by end of the second task", {str(k): dict(v) for k, v in sorted(A.items())}); print("by picture and first end", {str(k): dict(v) for k, v in B.items()})
for g, i, j in H:
    if j["good"]: print(g, i, j["pic"], j["end"], "d", j["plan"]["plan"]["d"], "select", j["cm0"]["select"], "good", len(j["good"]), j["good"])
S = [json.loads(l) for g in glob.glob("runs/sr/stab.*.jsonl") for l in open(g) if l.endswith("\n")]
if S:
    print("stability sounds", len(S), "same in n phases", sorted(collections.Counter(s["same"] for s in S).items())); E = collections.defaultdict(list); P = collections.Counter()
    for s in S:
        E[s["ends"]["cm0"]].append(s["same"])
        for p, v in s["ends"].items(): P[p] += v == s["ends"]["cm0"]
    print("same as cm0 per phase", {p: round(v / len(S), 2) for p, v in P.items()})
    print("by end", [(hex(e)[-4:], len(v), max(v), round(sum(v) / len(v), 1)) for e, v in sorted(E.items(), key=lambda t: -sum(t[1]) / len(t[1]))[:40]])
