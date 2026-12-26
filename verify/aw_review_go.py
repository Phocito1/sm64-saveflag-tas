"""Skeptic queue: run a list of commands, at most N at once, each in a fresh process, log pids. Resumable: a job whose output file exists is skipped.
    python verify/aw_review_go.py <jobs.json> <workers>      jobs.json: [[output file, arg, arg, ...], ...]   args are given to our python"""
import json
import pathlib
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
jobs, n, run, t0 = json.load(open(sys.argv[1])), int(sys.argv[2]), [], time.time()
log = open(sys.argv[1] + ".log", "a")
todo = [j for j in jobs if not (ROOT / j[0]).exists()]
while todo or run:
    for p, j, t in list(run):
        if p.poll() is not None or time.time() - t > 900:
            if p.poll() is None:
                p.kill()
                print("KILLED after 900 s", j, file=log)
            run.remove((p, j, t))
            print(round(time.time() - t0), "end", p.returncode, j[0], round(time.time() - t), "s", file=log, flush=True)
    while todo and len(run) < n:
        j = todo.pop(0)
        p = subprocess.Popen([sys.executable] + j[1:], cwd=ROOT, stderr=open(str(ROOT / j[0]) + ".err", "w"), stdout=subprocess.DEVNULL)
        run.append((p, j, time.time()))
        print(round(time.time() - t0), "start pid", p.pid, j, file=log, flush=True)
    time.sleep(.5)
print("ALL DONE", round(time.time() - t0), file=log, flush=True)
