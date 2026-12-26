"""Skeptic job list 3: S-05. My own 20 plans (seed 4242) on the chosen head, three of the track's survivors and its old-head controls again. Power-on, input only."""
import glob
import json
import pathlib
P = "verify/aw_review_play.py"
jobs = []
for i, s in enumerate(sorted(glob.glob("runs/aw_review/su/rev_*.json"), key=lambda p: int(pathlib.Path(p).stem.split("_")[2]))):
    j = json.load(open(s))
    o = f"runs/aw_review/s5_{pathlib.Path(s).stem}.txt"
    jobs.append([o, P, o, s.replace("\\", "/"), "watch=5000"])
for s in ("rate_final/final_800_1", "rate_final/final_800_11", "rate/old_505_15", "rate/new_505_17", "rate_short/short_11_0"):
    if pathlib.Path(f"runs/su/{s}.json").exists():
        o = f"runs/aw_review/s5_again_{s.split('/')[1]}.txt"
        jobs.append([o, P, o, f"runs/su/{s}.json", "watch=5000"])
json.dump(jobs, open("runs/aw_review/jobs3.json", "w"))
a = [json.load(open(p)) for p in glob.glob("runs/aw_review/su/rev_*.json")]
b = [json.load(open(p)) for p in glob.glob("runs/su/rate_final/final*.json")]
print(len(jobs), "my plans", len(a), "different", len({str(x["input"]) for x in a}), "distinct plan ids", len({x["plan"]["i"] for x in a}), "shared with theirs", len({str(x["input"]) for x in a} & {str(x["input"]) for x in b}))
h = json.load(open("runs/su/prefix_best.json"))
print("prefix keys", {k: (v if len(str(v)) < 120 else "...") for k, v in h.items()}, "head", a[0]["head"], "first differing entry between two of my lists", next(i for i, (x, y) in enumerate(zip(a[0]["input"], a[1]["input"])) if x != y))
old = json.load(open("runs/final/saveflag_run_v2_checked.json"))["input"]
print("menu presses new", [(i + 1, v) for i, v in enumerate(a[0]["input"][:240]) if int(v, 16) >> 16], "old", [(i + 1, v) for i, v in enumerate(old[:240]) if int(v, 16) >> 16])
r = [json.loads(l) for l in open("runs/aw/r1.jsonl")]
print("r1 lines", len(r), "derailed", sum(1 for x in r if x["derail"]), "kept", sum(1 for x in r if x["derail"] and x["flags"] == "80deb6b2"), "names of kept", [x["name"] for x in r if x["flags"] == "80deb6b2"])
r = [json.loads(l) for l in open("runs/aw/r4.jsonl")]
print("r4 lines", len(r), "alive", [x["name"] for x in r if x["alive"]])
