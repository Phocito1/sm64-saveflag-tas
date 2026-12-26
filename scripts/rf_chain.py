"""S-12: 64-star ii8 hits (seeds 600 to 699) through the other settings, head states, real pictures. SEARCH ONLY (L2); good ones go to rf_check.py from power-on.
    python scripts/rf_chain.py <seconds> <setting>     setting ii: tests every new ii8 hit; ir, rr, ri: tests the hits that passed ii      -> runs/rf/dual.<setting>.jsonl"""
import glob, json, sys, time
import rf_lib as F
from rf_lib import D
secs, setting, t0 = float(sys.argv[1]), sys.argv[2], time.time()
o = D / f"dual.{setting}.jsonl"
done = {json.loads(l)["id"] for l in open(o)} if o.exists() else set()
w = F.World(setting)
while time.time() - t0 < secs:
    new = 0; ok = None
    if setting != "ii":
        ok = {json.loads(l)["id"] for l in open(D / "dual.ii.jsonl") if json.loads(l).get("changed")} if (D / "dual.ii.jsonl").exists() else set()
    for g in sorted(glob.glob(str(D / "hits.6??.jsonl"))):
        for i, l in enumerate(open(g)):
            if not l.endswith("\n"): break
            k = g.replace("\\", "/").split("/")[-1][5:-6] + f"_{i}"
            if k in done or ok is not None and k not in ok: continue
            j = json.loads(l)
            if not (j.get("changed") and j.get("alive")): continue
            done.add(k); new += 1; a = w.play(j["tail"], long=60)
            r = dict(id=k, set=setting, src_flags=j["flags"], src_end=j["end"]) | ({} if not a else dict(end=hex(a["end"]), pic=a["pic"], changed=a["changed"], flags=a["flags"], stars=a["stars"], alive=a["alive"], vi=a["vi"]))
            open(o, "a").write(json.dumps(r) + "\n"); print(r, flush=True)
    if not new: time.sleep(5)
