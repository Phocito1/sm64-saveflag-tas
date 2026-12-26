"""Third job list: the working plans of a third S-07 head (h22a index 4), and the ninth S-06 input, whose file is missing in runs/sh/po (rebuilt from hits.76.jsonl, line 6)."""
import json
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/sh_review"
head = json.load(open(ROOT / "runs/su/prefix_best.json"))["input"]
j = json.loads(open(ROOT / "runs/sh/hits.76.jsonl").read().splitlines()[5])
(D / "in_hits.76_5.json").write_text(json.dumps(dict(name="hits.76_5", input=head + j["tail"])))
full = json.load(open(ROOT / "runs/sh/key_4976_full.json"))["input"]
rows = [json.loads(l) for l in open(ROOT / "runs/sh/hits.76.jsonl")]
print("key_4976_full is line", [i for i, r in enumerate(rows) if head + r["tail"] == full], "of hits.76.jsonl; without the last entries:", [i for i, r in enumerate(rows) if (head + r["tail"])[:2300] == full[:2300]])
seen = {}
for n, f in enumerate(sorted(D.glob("in_hits.*.json"))):
    if "_v" not in f.stem:
        a = json.load(open(f))["input"]
        seen.setdefault(json.dumps(a[:2294]), []).append(f.stem)
print("the nine inputs, grouped by equal input up to the derail poll:", list(seen.values()))
jobs = ["hit_hits.76_5 ; runs/sh_review/in_hits.76_5.json ; "] + [f"rate_{f.stem} ; runs/sh_review/rate4/{f.name} ; end=9994 trace=2300-2304" for f in sorted((D / "rate4").glob("*.json"))]
(D / "jobs3.txt").write_text("\n".join(jobs))
print(len(jobs), "jobs")
