"""Runs a job file for verify/yr_play.py, at most k at once, finished ones skipped. python verify/yr_jobs.py <jobs.txt> <k>"""
import pathlib, subprocess, sys, time
D = pathlib.Path("runs/yr_review"); jobs, run = [l.split() for l in open(sys.argv[1]) if l.strip() and l[0] != "#"], []
while jobs or run:
    while jobs and len(run) < int(sys.argv[2]):
        j = jobs.pop(0)
        if (D / f"{j[0]}.json").exists(): continue
        run.append((j, subprocess.Popen([sys.executable, "verify/yr_play.py", *j], stdout=subprocess.DEVNULL, stderr=open(D / f"{j[0]}.err", "w"))))
    time.sleep(0.5)
    for q in list(run):
        if q[1].poll() is not None:
            run.remove(q); print(time.strftime("%H:%M:%S"), q[0][0], "exit", q[1].returncode, flush=True)
