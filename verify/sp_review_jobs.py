"""Skeptic review of S-01, S-02, S-03: runs verify/sp_review_play.py jobs in fresh processes. Resumable (a job with a result file is skipped).
    python verify/sp_review_jobs.py <set name> <parallel>"""
import glob
import json
import pathlib
import random
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/sp_review"
D.mkdir(exist_ok=True)
R = "runs/saveflag_run_"
J = []
which, par = sys.argv[1], int(sys.argv[2])
if which == "full":
    for k in "ab":
        for r in ("fast_3", "v3", "fast_4", "v2", "fast_1", "fast_2"):
            J.append((f"full_{r}_{k}", f"{R}{r}.json", [f"shot=runs/sp_review/shot_{r}"] if k == "a" else []))
        J.append((f"full_us1key_{k}", "runs/ext_review/us1key_plain.json", []))
    for r in ("fast_3", "v3", "fast_4", "v2", "fast_1", "fast_2"):
        J.append((f"stereo_{r}", f"{R}{r}.json", ["stereo"]))
if which == "hits":
    for h in ("355_0", "357_0", "357_1", "374_0"):
        J.append((f"hit_{h}", f"runs/fast/po/farm.{h}.json", []))
        J.append((f"hit_{h}_st", f"runs/fast/po/farm.{h}.json", ["stereo"]))
    for h in ("297_0", "371_0", "371_1", "372_0", "374_1", "375_0", "376_0", "376_1", "372_1", "374_2", "375_1", "376_4", "82_1", "82_7", "82_15", "82_24", "82_36", "82_47", "82_58"):
        J.append((f"hit_{h}", f"runs/fast/po/farm.{h}.json", []))
if which == "opt":
    for r in ("fast_3", "fast_4", "v3"):
        for k in ("interp", "cpuinterp", "rspinterp", "expansion"):
            J.append((f"opt_{r}_{k}", f"{R}{r}.json", ["opt=" + k] + (["quick"] if k != "expansion" else [])))
    for r in ("fast_3", "fast_4", "v3", "v2"):
        for k in ("j:4096", "j:4095", "j:4090", "j:4000", "s:1", "a:1", "p:1"):
            J.append((f"knob_{r}_{k.replace(':', '')}", f"{R}{r}.json", ["dll=external/n64headless_rob/libn64.dll", "knobs=" + k, "quick"]))
if which == "random":
    rng, pool = random.Random(777), {}
    for g in sorted(glob.glob(str(ROOT / "runs/fast/pics.*.jsonl"))):
        for line in open(g):
            if line.endswith("\n"):
                q = json.loads(line)
                pool.setdefault(q.get("fam"), []).append(q)
    (D / "rand").mkdir(exist_ok=True)
    fams = sorted(pool, key=str)
    print({str(f): len(pool[f]) for f in fams}, flush=True)
    for i in range(32):
        q = rng.choice(pool[fams[i % len(fams)]])
        f = D / f"rand/{i}.json"
        f.write_text(json.dumps(q))
        J.append((f"rand_{i}", str(f), []))
if which == "surv":     # do the new hits at least survive in the other settings? full 5000 frame watch
    for h in ("355_0", "374_0", "357_0", "357_1"):
        for k in ("interp", "rspinterp", "cpuinterp"):
            J.append((f"surv_{h}_{k}", f"runs/fast/po/farm.{h}.json", ["opt=" + k, "watch=5000"]))
run = []
for name, src, args in J:
    out = D / f"{name}.json"
    if out.exists():
        continue
    while len(run) >= par:
        time.sleep(0.5)
        run = [p for p in run if p.poll() is None]
    run.append(subprocess.Popen([sys.executable, str(ROOT / "verify/sp_review_play.py"), str(out), src, *args], cwd=ROOT, stdout=open(D / f"{name}.err", "w"), stderr=subprocess.STDOUT))
for p in run:
    p.wait()
print("done", which, flush=True)
