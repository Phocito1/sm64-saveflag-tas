"""S-12: status of hits, checks, full runs (reads logs only)."""
import glob, json, sys, os
kind = lambda f, s: "" if not f else ("door " if int(f, 16) & 0x80 else "") + ("key2 " if int(f, 16) & 0x20 else "") + ("moat " if int(f, 16) & 0x200 else "") + ("<50" if s < 50 else "") 
du = {}
for g in glob.glob("runs/rf/dual.*.jsonl"):
    for l in open(g):
        j = json.loads(l); du.setdefault(j["id"], {})[j["set"]] = f"{j.get('end','-')[-4:]} {j.get('flags','no derail')} {'alive' if j.get('alive') else 'stops'}"
for g in sorted(glob.glob("runs/rf/hits.*.jsonl")):
    sd = g.split(".")[-2]
    if int(sd) < 400 and "all" not in sys.argv: continue
    for i, l in enumerate(open(g)):
        j = json.loads(l); print(f"h{sd}_{i}", j["set"], j["want"], j["end"][-4:], j["st"][:4], j["flags"], j["stars"], "alive" if j["alive"] else "stops", kind(j["flags"], j["stars"]), "|", du.get(f"{sd}_{i}", ""))
print("--- power-on")
for g in sorted(glob.glob("runs/rf/po/*.json"), key=os.path.getmtime):
    if ".list." in g: continue
    j = json.load(open(g)); print(os.path.basename(g)[:-5], "derail", j["derail"], j["flagword"], j["stars"], "grounds", j["grounds"], "alive" if j["alive"] else "stops", j["end"], j["end_vi"], "last input", j["LAST_INPUT_VI"], "star", j["GRAND_STAR_VI"], "credits", j["CREDITS_VI"])
