"""Skeptic review of S-01: recount from the raw logs (runs/fast/po, runs/fast/survey, runs/fast/farm.*.jsonl). Reads only."""
import collections
import glob
import json
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]


def res(f):
    t = open(f).read()
    return json.loads(t[7:]) if t.startswith("RESULT ") else None


print("== power-on checks of key hits, by picture")
P = collections.defaultdict(list)
for f in sorted(glob.glob(str(ROOT / "runs/fast/po/*.txt"))):
    r = res(f)
    if r:
        src = json.load(open(f[:-3] + "json"))
        P[r["pic"], src.get("pic")].append((pathlib.Path(f).stem, r["flags"], r["hit"], r["alive"], r["gap"], r["odd"][0][0] if r["odd"] else None, r["derail"]))
for k, v in P.items():
    print("pic from power-on", k[0], "from state", k[1])
    for q in v:
        print("   ", *q)
print("== survey (random derails from power-on)")
n = collections.Counter()
for f in sorted(glob.glob(str(ROOT / "runs/fast/survey/*.txt"))):
    r = res(f)
    if not r:
        continue
    fam = str(json.load(open(f[:-3] + "json")).get("fam")).split("_")[0]
    k = "no derail" if not r["derail"] else "alive" if r["alive"] else "dead"
    n[fam, k, "late" if r["derail"] and r["alive"] and r["gap"] > 60 else ""] += 1
print(dict(n))
print("== key hits from states")
S = collections.Counter()
for g in glob.glob(str(ROOT / "runs/fast/farm.*.jsonl")):
    for line in open(g):
        if line.startswith('{"HIT"') and line.endswith("\n"):
            j = json.loads(line)
            S[j["pic"], bool(j.get("key")), bool(j.get("alive"))] += 1
for k, v in sorted(S.items()):
    print("  ", k, v)
