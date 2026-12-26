"""Skeptic review of S-01 to S-03: one line per result of verify/sp_review_play.py.   python verify/sp_review_sum.py <name prefix> [w = writes outside sound memory]"""
import glob
import json
import pathlib
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
for f in sorted(glob.glob(str(ROOT / f"runs/sp_review/{sys.argv[1]}*.json"))):
    r = json.load(open(f))
    print(r["name"], "| input", r["LAST_INPUT_VI"], "star", r["GRAND_STAR_VI"], "credits", r["CREDITS_VI"], "| derail", r["derail"], r["pic"], r["tasks"][0]["first"][0] if r["tasks"] else "", "flags", r["flagword"], "stars", r["stars"],
          "| alive", r["alive"], "longest", r["longest_after"], "tasks", r["ntasks"], "sound", r["sound"], "level", r["levels"][-1], "end", r["end_vi"], "sha", r["input_sha1"], r["seconds"], "s")
    if len(sys.argv) > 2:
        for t in r["tasks"]:
            print("      ", t["vi"], t["first"], "long", t["long"], "reads", t["reads"], [w for w in t["writes"] if not 0x1CE000 <= int(w[0], 16) < 0x1FF000][:12])
