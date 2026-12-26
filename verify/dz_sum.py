"""Summary of the S-13/S-14 review logs. python verify/dz_sum.py"""
import json, glob, collections, pathlib
D = pathlib.Path("runs/dz_review")
print("== xr_play (ii8, full)")
for g in sorted(D.glob("xr_*.json")):
    r = json.load(open(g)); print(" ", g.stem, "sound", r["sound"], "derail", r["derail"], "LI", r["LAST_INPUT_VI"], "star", r["GRAND_STAR_VI"], "credits", r["CREDITS_VI"], "flags", r["flagword"], "stars", r["stars"], r["end"], "end_vi", r["end_vi"], "bad", r["controller_check"], "calls", len(r["calls"]))
print("== dz_play")
for g in sorted(D.glob("c*_*.json")) + sorted(D.glob("w*_*.json")) + sorted(D.glob("p*_*.json")):
    r = json.load(open(g)); print(" ", r["name"].ljust(18), "derail", r["derail"], r["list_ends"][:1], r["flagword"], "alive" if r["alive"] else "STOPS", "USABLE" if r["usable"] else "-", r["LAST_INPUT"], r["STAR"], r["CREDITS"], r["end"], [w[:3] for w in r["writes"] if w[5] == 1 and not 0x227000 <= int(w[1], 16) < 0x228000][:2])
print("== mute")
for f in sorted(D.glob("mute_*.jsonl")):
    t = collections.defaultdict(collections.Counter); ch = []; b = collections.defaultdict(set); own = {}
    for l in open(f):
        j = json.loads(l); k = (j["pic"], j["idx"], j["core"], j["knobs"], str(j["derail"]))
        if "own" not in j: t[k]["no derail"] += 1; continue
        t[k][j["kind"] + ": " + ("select" if j["select"] else "no select") + (" alive" if j["alive"] else " stops")] += 1; own[k] = (j["own"], j["moment"][1] if j["moment"] else None)
        if j["kind"] == "fits": b[k].add(j["d"])
        if "chain" in j: ch.append((k[0], k[2], k[3], j["kind"], j["chain"]))
    for k, v in t.items(): print(" ", k, "own", own.get(k), "distinct fit blocks", len(b[k])); [print("      ", a, n) for a, n in sorted(v.items())]
    for c in ch: print("   chain", *c)
