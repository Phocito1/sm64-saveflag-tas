"""Skeptic review of S-12: recount of its logs. No emulator."""
import collections, glob, json, re, os
R = "runs/rf/"
n = collections.Counter()
for g in glob.glob(R + "draw.*.log"):
    best = {}
    for l in open(g):
        m = re.search(r"\{.*?\}", l)
        if m and "'pictures'" in m[0]:
            d = eval(m[0]); best = d if d["pictures"] >= best.get("pictures", 0) else best
    n["pictures"] += best.get("pictures", 0); n["old"] += best.get("old", 0)
print("draw logs", dict(n))
H = collections.Counter(); T = collections.defaultdict(set)
for g in sorted(glob.glob(R + "hits.*.jsonl")):
    k = os.path.basename(g)
    for l in open(g):
        j = json.loads(l); f = int(j.get("flags", "0") or "0", 16) if isinstance(j.get("flags"), str) else 0
        fast = bool(f & 0xA0) and bool(f & 0x200) and j.get("stars", 99) < 50
        H[k, j.get("set"), "changed" if j.get("changed") else "-", "alive" if j.get("alive") else "dead", "fast" if fast else "", j.get("flags"), j.get("stars")] += 1
for a, b in sorted(H.items(), key=str): print(a, b)
for g in ("dual.ii.jsonl", "dual.rr.jsonl", "dual.ri.jsonl"):
    c = collections.Counter()
    for l in open(R + g): j = json.loads(l); c["changed" if j["changed"] else "no", "alive" if j["alive"] else "dead", j["flags"]] += 1
    print(g, dict(c))
print("steer 43x", [open(g).read().splitlines()[-1][:300] for g in sorted(glob.glob(R + "steer.43*.log"))])
for f in sorted(glob.glob(R + "po/*rf_*.json")) + sorted(glob.glob(R + "po/*v3*.json")) + sorted(glob.glob(R + "po/*ac_2*.json")) + sorted(glob.glob(R + "po/*us1*.json")):
    j = json.load(open(f)); print(os.path.basename(f), j["dll"][-20:-10], j["args"], j["LAST_INPUT_VI"], j["GRAND_STAR_VI"], "derail", j["derail"], j["tasks"][0]["first"][0] if j["tasks"] else None, j["flagword"], j["stars"], j["alive"], j["end"], j["end_vi"], j["list_sha1"])
print(open(R + "allstates.log").read()[:2700])
