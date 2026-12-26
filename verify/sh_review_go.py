"""Run the jobs of a file ("name | movie | options") with sh_review_play.py, fresh process each, at most <par> at once, time limit per job, resumable.
    python verify/sh_review_go.py <jobs.txt> <par> <limit seconds>"""
import pathlib
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/sh_review"
jobs = [[a.strip() for a in l.split(" ; ")] for l in open(sys.argv[1]) if l.strip()]
par, limit, live = int(sys.argv[2]), float(sys.argv[3]), []
jobs = [j for j in jobs if not (D / f"{j[0]}.txt").exists()]
while jobs or live:
    for q in live[:]:
        if q[0].poll() is not None or time.time() - q[1] > limit:
            if q[0].poll() is None:
                q[0].kill()
                print("KILLED at the time limit", q[2], flush=True)
            live.remove(q)
    while jobs and len(live) < par:
        j = jobs.pop(0)
        # the venv launcher starts a child python, so use the real interpreter through -m venv's exe and kill by process group on timeout
        live.append((subprocess.Popen([sys.executable, str(ROOT / "verify/sh_review_play.py"), str(D / f"{j[0]}.txt"), str(ROOT / j[1])] + (j[2].split() if len(j) > 2 else []),
                                      stdout=open(D / "go.out", "a"), stderr=open(D / f"{j[0]}.err", "w")), time.time(), j[0]))
    time.sleep(.5)
print("done", flush=True)
