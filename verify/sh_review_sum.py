"""One line per replay of runs/sh_review. python verify/sh_review_sum.py [name prefix]"""
import json
import pathlib
import re
import sys
D = pathlib.Path(__file__).resolve().parents[1] / "runs/sh_review"
pre = sys.argv[1] if len(sys.argv) > 1 else ""
for f in sorted(D.glob("*.txt")):
    t = open(f).read()
    if "RESULT " not in t or not f.stem.startswith(pre):
        continue
    r = json.loads(t.split("RESULT ", 1)[1].splitlines()[0])
    far = re.search(r"poll 23?0?2? ?.*", "")
    p = re.findall(r"poll (\d+) vi (\d+) level \d+ act \w+ pos \[(-?\d+), (-?\d+), (-?\d+)\].*camera space \[(-?\d+).*warp (0x\w+) (\d+)", t)
    step = next((q for q in p if abs(int(q[4])) > 6e7), None)
    print(f"{f.stem:24} derail {r['derail']} pic {r['pic']} tasks {r['ntasks']} alive {r['alive']} still {r['still']} stops {[tuple(s[:2]) for s in r['stops']]} levels {[(l[0], l[2], l[3]) for l in r['levels'][5:]]} flag {r['flagword']} at {[x[0] for x in r['flags'] if x[2][:8] != '00000000']} "
          f"star {r['star']} credits {r['credits']} end {r['end_vi']}/{r['end_poll']} snd {r['sound']} w {[x['w'][:2] for x in r['tasks'][:3]]} step {step}")
