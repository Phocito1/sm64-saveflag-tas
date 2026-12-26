"""Skeptic review of S-11: were pictures paired with list ends of the audio buffer that the same setting really uses? And recount of the cache trials and the steering. No emulator."""
import collections, glob, json, sys
sys.path.insert(0, "scripts")
R = "runs/ss/"
def rows(p):
    for g in sorted(glob.glob(R + p)):
        for l in open(g):
            if l.endswith("\n"): yield g.replace("\\", "/").split("/")[-1], json.loads(l)
X = collections.Counter()
for g, j in rows("j8.*.jsonl"):
    for x in j["s"]: X["ii8 recordings (j8)", "second" if x[0] > 0x1D4000 else "first"] += 1
for g, j in rows("st8.*.jsonl"):
    for x in j["s"]: X["ii8 steering (st8)", "second" if x[0] > 0x1D4000 else "first"] += 1
from sh_scan import merged
S, P, _ = merged()
print("rr recordings (merged): share of ends in the second buffer", round(sum(v for k, v in P.items() if k > 0x1D4000) / sum(P.values()), 4), "ends", len(P))
for a, b in sorted(X.items()): print(a, b)
B = collections.Counter(); W = []
for g, j in rows("live.*.jsonl"):
    e = int(j["end"], 16); B[g, j.get("band"), "second" if e > 0x1D4000 else "first"] += 1
print("places and narrow writes by band and buffer:"); [print("  ", a, b) for a, b in sorted(B.items())]
H = collections.Counter()
for g, j in rows("hits.*.jsonl"):
    if j.get("end"): H[j["mode"], j["pic"], j["end"], j["writes"][0][0]] += 1
print("hits by end:"); [print("  ", a, b) for a, b in sorted(H.items())]
V = collections.defaultdict(collections.Counter)
for g, j in rows("st.*.jsonl"): c = V[j["mode"], j["pic"]]; c["variants"] += 1; c["sounds"] += j["sounds"]; c["hits"] += j["hits"]
print("steering:"); [print("  ", a, dict(b)) for a, b in sorted(V.items())]
print("rr total", sum(c["variants"] for a, c in V.items() if a[0] == "rr"), sum(c["sounds"] for a, c in V.items() if a[0] == "rr"))
T = collections.Counter(); Q = collections.defaultdict(collections.Counter)
for p in ("cache.2?.jsonl", "cache.30.jsonl"):
    for g, j in rows(p): 
        T["rows"] += 1; T["dirty"] += bool(j["dirty"]); Q[j["tag"]]["n"] += 1; Q[j["tag"]]["stop"] += not j["alive"]; Q[j["tag"], "dirty" if j["dirty"] else "clean"]["n"] += 1; Q[j["tag"], "dirty" if j["dirty"] else "clean"]["select"] += bool(j["sel"])
print(dict(T)); [print("  ", a, dict(b)) for a, b in sorted(Q.items(), key=str)]
Q = collections.defaultdict(collections.Counter)
for g, j in rows("poke.*.jsonl"): Q[j["tag"]]["n"] += 1; Q[j["tag"]]["stop"] += not j["alive"]; Q[j["tag"]]["select"] += bool(j["sel"])
print("poke"); [print("  ", a, dict(b)) for a, b in sorted(Q.items(), key=str)]
C = collections.Counter()
for g in glob.glob(R + "chk/*.*.json"):
    j = json.load(open(g)); print("  chk", g.replace("\\", "/").split("/")[-1], {k: j.get(k) for k in ("set", "derail", "select", "alive", "end", "end_vi", "tasks")}, j["writes"][:1], j.get("odd", [])[:1])
