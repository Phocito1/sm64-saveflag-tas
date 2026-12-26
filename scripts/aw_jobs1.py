"""S-04 step 1 jobs: which poll reaches which task. One poll changed at a time in the best run. -> runs/aw/j1.jsonl"""
import json
import pathlib
D = pathlib.Path(__file__).resolve().parents[1] / "runs/aw"
D.mkdir(parents=True, exist_ok=True)
base = "runs/final/saveflag_run_v2_checked.json"
e = [int(v, 16) for v in json.load(open(D.parents[1] / base))["input"]]
jobs = [dict(name="base", base=base, keep="runs/aw/base.pkl"), dict(name="base2", base=base)]
A, B, Z, START, R, CD = (x << 16 for x in (0x8000, 0x4000, 0x2000, 0x1000, 0x10, 0x04))
for p in (2311, 2310, 2309, 2312, 2308, 2307, 2313, 2306, 2305):
    v = e[p - 1]
    for n, w in (("start", v ^ START), ("stick", v ^ 0xB0), ("noR", v & ~R), ("Z", v ^ Z), ("A", v ^ A), ("CD", v ^ CD)):
        jobs.append(dict(name=f"p{p}_{n}", base=base, set={str(p): f"{w:08x}"}, keep=f"runs/aw/p{p}_{n}.pkl" if p in (2309, 2310, 2311) and n in ("start", "stick") else 0))
(D / "j1.jsonl").write_text("".join(json.dumps(j) + "\n" for j in jobs))
print(len(jobs))
