"""Skeptic review: runs verify/xr_play.py jobs, at most N fresh processes. Skips finished ones.   python verify/xr_jobs.py <jobs file> <parallel>    line: <name> <list> [options]"""
import pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/xr_review"
jobs = [l.split() for l in open(sys.argv[1]) if l.strip() and l[0] != "#"]
run = []
for j in jobs:
    out = D / f"{j[0]}.json"
    if out.exists():
        continue
    while len(run) >= int(sys.argv[2]):
        run = [p for p in run if p.poll() is None]
        time.sleep(0.5)
    err = open(D / f"{j[0]}.err", "w")
    run.append(subprocess.Popen([sys.executable, str(ROOT / "verify/xr_play.py"), str(out), str(D / "lists" / f"{j[1]}.json"), *j[2:]], cwd=ROOT, stdout=err, stderr=err))
for p in run:
    p.wait()
print("done")
