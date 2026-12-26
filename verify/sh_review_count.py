"""Recount the numbers of S-06 and S-07 from their own logs."""
import collections
import glob
import json
import pathlib
import re
ROOT = pathlib.Path(__file__).resolve().parents[1]
S, PO = ROOT / "runs/sh", ROOT / "runs/sh/po"


def res(f):
    t = open(f).read()
    return json.loads(t.split("RESULT ", 1)[1].splitlines()[0]) if "RESULT " in t else None


head = json.load(open(ROOT / "runs/su/prefix_best.json"))["input"]
full = json.load(open(S / "key_4976_full.json"))["input"]
C, D = collections.Counter(), []
for f in sorted(PO.glob("*.txt")):
    r = res(f)
    g = "direct" if re.match(r"d\d_", f.stem) else "after_v" if "_v" in f.stem else "statehit" if f.stem.startswith(("hits", "after")) else "other"
    if not r:
        C[g, "no result"] += 1
        continue
    C[g, "plays"] += 1
    C[g, "key"] += r["key"]
    C[g, "alive"] += r["alive"]
    C[g, "changed block"] += r["hit"] is not None
    if g in ("statehit", "after_v", "other") or r["key"] or r["hit"]:
        j = f.with_suffix(".json")
        inp = head + json.load(open(j)).get("tail", []) if j.exists() else None
        print(f"{f.stem:20} pic {r['pic']} derail {r['derail']} key {r['key']} {r['flags']} stars {r['stars']} alive {r['alive']} gap {r['gap']} watched {r['end_vi'] - (r['derail'] or 0)} writes {r['writes'][:2]} ends {[o[0] for o in r['odd'][:3]]}", "= key_4976_full" if inp == full else "")
print(dict(C))
c = collections.Counter()
seen = set()
for f in sorted(PO.glob("d?_*.txt")):
    r = res(f)
    if r:
        c[r["odd"][0][0] if r["odd"] else None, r["alive"], r["derail"], r["pic"]] += 1
        seen.add(json.dumps(json.load(open(f.with_suffix(".json")))["tail"]))
print("direct plays", sum(c.values()), "different tails", len(seen))
for k, n in c.most_common():
    print("  ", k, n)
print("direct: watched", collections.Counter(r["end_vi"] - r["derail"] for r in map(res, PO.glob("d?_*.txt")) if r and r["derail"] and not r["alive"]).most_common(6))
print("== state hits in hits.*.jsonl")
for f in sorted(S.glob("hits.*.jsonl")):
    q = [json.loads(l) for l in open(f) if l.endswith("\n")]
    if q:
        print(f.name, len(q), "key", sum(bool(a["key"]) for a in q), "alive", sum(bool(a["alive"]) for a in q), collections.Counter((a["pic"], a["flags"]) for a in q).most_common(8))
print("== calibration")
q = [json.loads(l) for f in sorted(S.glob("calib.*.jsonl")) for l in open(f) if l.endswith("\n")]
print(len(q), "rows, keys of a row", sorted(q[0]))
for k in ("alive", "key"):
    print(k, sum(bool(a.get(k)) for a in q))
print("== steering")
for f in sorted(S.glob("st*.jsonl")):
    q = [json.loads(l) for l in open(f) if l.endswith("\n")]
    if q:
        print(f.name, len(q), {k: (v if len(str(v)) < 60 else "..") for k, v in q[0].items()})
print("== fast logs, last lines")
for f in sorted(S.glob("fast.*.log"), key=lambda p: int(p.stem.split(".")[1])):
    l = open(f).read().splitlines()
    print(f.name, "|", l[-1][:230] if l else "")
print("== places")
for f in sorted(S.glob("fplaces.*.jsonl")):
    for l in open(f):
        a = json.loads(l)
        print(f.name, l[:260].strip())
        break
print("== S-07")
c = collections.Counter()
for f in sorted((ROOT / "runs/s07/rate").glob("*.txt")) + sorted((ROOT / "runs/s07/try22").glob("*.txt")):
    t = open(f).read()
    end = t.splitlines()[-1]
    first = re.search(r"derail (\w+) tasks with long dma (\d+) (.*) moving (\w+) longest stand-still (\d+)", end)
    p = {int(m[0]): m[1] for m in re.findall(r"^(\d{4}) (vi .*)$", t, re.M)}
    far = re.search(r"p \[(-?\d+), (-?\d+), (-?\d+)\].*yaw (-?\d+).*camera space \[(-?\d+)", p.get(2302, ""))
    warp = re.search(r"warp (0x\w+) (\d+)", p.get(2303, "")) if 2303 in p else None
    cg = re.findall(r"level 16 vi (\d+)", t)
    print(f.stem, "derail", first[1], "ntasks", first[2], "moving", first[4], "gap", first[5], "far", far.groups() if far else None, "warp", warp.groups() if warp else None, "castle", cg[1:], "saveblock" if "save block" in t else "", "first", first[3][:70])
    c["derail " + first[1], "moving " + first[4], "castle " + str(cg[1:])] += 1
for k, n in sorted(c.items()):
    print("  ", k, n)
