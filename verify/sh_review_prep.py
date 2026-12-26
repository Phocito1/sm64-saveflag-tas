"""Write the job list of the S-06 / S-07 review, and compare the claimed input lists with the files they come from."""
import json
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/sh_review"
D.mkdir(exist_ok=True)


def lst(p):
    return json.load(open(ROOT / p))["input"]


head = lst("runs/su/prefix_best.json")
v3 = lst("runs/final/saveflag_run_v3_checked.json")
for p in ("runs/sh/key_4976_full.json", "runs/s07/exit_best.json", "runs/s07/exit_12.json", "runs/s07/exit_then_v3.json"):
    a = lst(p)
    j = json.load(open(ROOT / p))
    k = next((i for i, (x, y) in enumerate(zip(a, head)) if x != y), min(len(a), len(head)))
    k3 = next((i for i, (x, y) in enumerate(zip(a, v3)) if x != y), None)
    print(p, "polls", len(a), "| S-05 head", len(head), "equal up to entry", k, "| v3 equal up to entry", k3, "| keys", {x: (y if len(str(y)) < 90 else "..") for x, y in j.items() if x != "input"})
    if p.endswith("full.json"):
        t = json.load(open(ROOT / "runs/sh/po/hits.76_0.json"))["tail"]
        print("   head + tail of hits.76_0 equal:", a == head + t)
jobs = []
K, X, Y = "runs/sh/key_4976_full.json", "runs/s07/exit_best.json", "runs/s07/exit_12.json"
jobs += [("key_a", K, ""), ("key_b", K, ""), ("exit_a", X, "trace=2296-2330"), ("exit_b", X, "trace=2296-2330"), ("exit12_a", Y, "trace=2296-2330"), ("exit12_b", Y, "trace=2296-2330")]
jobs += [("key_stereo", K, "menu=m64|161|214 end=6500"), ("exit_stereo", X, "menu=m64|161|214 end=6500 trace=2243-2256"), ("exit12_stereo", Y, "menu=m64|161|214 end=6500 trace=2243-2256")]
jobs += [("exit_R0", X, "set=" + ",".join(f"{p}:00000000" for p in range(2305, 2365)))]
jobs += [("v3_full", "runs/final/saveflag_run_v3_checked.json", "full")]
# the 20 plays with changed inputs after the write were watched for only 400 frames by the track: play them again, longer
for f in sorted((ROOT / "runs/sh/po").glob("hits.*_v*.json")):
    j = json.load(open(f))
    p = D / f"in_{f.stem}.json"
    p.write_text(json.dumps(dict(name=f.stem, input=head + j["tail"])))
    jobs.append((f"after_{f.stem}", str(p.relative_to(ROOT)).replace("\\", "/"), ""))
# the six hits that were watched for only 700 frames
for s in ("hits.76_0", "hits.76_1", "hits.76_2", "hits.76_3", "hits.76_4", "hits.121_18", "hits.121_19", "hits.121_20"):
    f = ROOT / f"runs/sh/po/{s}.json"
    if f.exists():
        j = json.load(open(f))
        p = D / f"in_{s}.json"
        p.write_text(json.dumps(dict(name=s, input=head + j["tail"])))
        jobs.append((f"hit_{s}", str(p.relative_to(ROOT)).replace("\\", "/"), ""))
jobs += [("key_exp", K, "opt=expansion end=6500"), ("exit_exp", X, "opt=expansion end=6500"), ("key_cpuint", K, "opt=cpuinterp end=5400"), ("key_rspint", K, "opt=rspinterp end=5400"), ("exit_cpuint", X, "opt=cpuinterp end=5600 trace=2300-2326"),
         ("exit_rspint", X, "opt=rspinterp end=5600 trace=2300-2326")]
(D / "jobs1.txt").write_text("\n".join(" ; ".join(j) for j in jobs))
print(len(jobs), "jobs")
