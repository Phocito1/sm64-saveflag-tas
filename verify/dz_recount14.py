"""Recount of the S-14 logs for the review. python verify/dz_recount14.py"""
import json, glob, collections, pathlib, math
D = pathlib.Path("runs/co"); C = collections.Counter
def L(n): return [json.loads(l) for l in open(D / n)]
def wil(k, n):
    z = 1.96; p = k / n; a = 1 + z*z/n; b = p + z*z/2/n; c = z*math.sqrt(p*(1-p)/n + z*z/4/n/n); return f"{(b-c)/a:.0%}-{(b+c)/a:.0%}"
for f in ("cloud.jsonl", "cloud_all.jsonl", "cloud_hold.jsonl", "cloud_noise.jsonl", "cloud_rep2.jsonl", "cloud_rep.jsonl"):
    r = L(f); g = collections.defaultdict(list)
    for x in r: g[x["mode"], x["name"]].append(x)
    print("==", f, len(r), "rows,", len(g), "groups")
    for k, v in sorted(g.items(), key=lambda q: -sum(x["usable"] for x in q[1]) / len(q[1]))[:14]:
        u = [x["i"] for x in v if x["usable"]]; print("  ", *k, f"{len(u)} of {len(v)}", wil(len(u), len(v)), "i", min(x["i"] for x in v), max(x["i"] for x in v), "distinct i", len({x["i"] for x in v}), "ends", C(x["derail"][2] if x["derail"] else None for x in v).most_common(5), "usable", u)
h = L("cloud_hold.jsonl"); five = {"h602_12", "h601_3", "h121_0", "h602_13", "h603_12"}
ok = {i for x in h if x["name"] in five and x["usable"] for i in [x["i"]]}; al = {x["i"] for x in h}; print("any of five", len(ok), "of", len(al))
base = {x["i"]: x["sizes"] for x in h if x["name"] == "h602_12"}
print("knob groups of h602_12: rdp0 usable", C((x["knobs"].get("7", 0) == 0, x["usable"]) for x in h if x["name"] == "h602_12"))
print("cache", C((x["knobs"].get("11"), x["usable"]) for x in h if x["name"] == "h602_12"))
print("== power-on"); 
for g in sorted(glob.glob("runs/co/po_*.json")) + sorted(glob.glob("runs/co/full_*.json")):
    r = json.load(open(g)); print("  ", pathlib.Path(g).stem, "glitch", r["glitch"], "first", r.get("first", [None])[0], "flags", r["flags"], "alive", r["alive"], "land", r["land"], "LI", r["last_input_vi"], "star", r["star"], "cr", r["credits"], "lv", [x[2] for x in r["levels"] if x[0] == 18][:1])
print("== battery"); b = collections.defaultdict(list)
for x in L("battery.jsonl"): b[x.get("run")].append(x)
for k, v in b.items(): print("  ", k, len(v), "glitch", sum(bool(x["glitch"]) for x in v), "land", sum(x["land"] for x in v), "land+alive", sum(x["land"] and x["alive"] for x in v), [(x.get("cfg") or x.get("mode"), x["knobs"]) for x in v if x["land"] and x["alive"]][:6])
print("== phase"); b = collections.defaultdict(list)
for x in L("phase.jsonl"): b[x.get("run") or x.get("name")].append(x)
for k, v in b.items(): print("  ", k, len(v), list(v[0])[:14], "usable", sum(bool(x.get("usable", x.get("land") and x.get("alive"))) for x in v))
