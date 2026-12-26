"""S-12: which ii8 hits also hit in the other settings? Plays every known hit from the head state (poll 2242) of each setting with real pictures. SEARCH ONLY (states, L2); good ones go to rf_check.py from power-on.
    python scripts/rf_dual.py <setting> <seconds>       -> runs/rf/dual.<setting>.jsonl (waits for new hits)"""
import glob, json, sys, time
import rf_lib as F
from rf_lib import D, L
setting, secs, t0 = sys.argv[1], float(sys.argv[2]), time.time()
o = D / f"dual.{setting}.jsonl"
done = {json.loads(l)["id"] for l in open(o)} if o.exists() else set()
w = F.World(setting)
while True:
    new = 0
    for g in sorted(glob.glob(str(D / "hits.*.jsonl"))):
        for i, l in enumerate(open(g)):
            if not l.endswith("\n"): break
            j = json.loads(l); k = g.replace("\\", "/").split("/")[-1][5:-6] + f"_{i}"
            if k in done or not (j.get("changed") and j.get("alive")): continue
            done.add(k); new += 1
            a = w.play(j["tail"], long=60)
            r = dict(id=k, src=j["set"], src_flags=j["flags"], set=setting) if not a else dict(id=k, src=j["set"], src_flags=j["flags"], set=setting, end=hex(a["end"]), pic=a["pic"], changed=a["changed"], flags=a["flags"], stars=a["stars"], alive=a["alive"], vi=a["vi"])
            open(o, "a").write(json.dumps(r) + "\n"); print(r, flush=True)
    if time.time() - t0 > secs: break
    if not new: time.sleep(10)
