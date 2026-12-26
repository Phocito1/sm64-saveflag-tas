"""Runs a list of commands with at most N at a time.  python verify/ext_review_pool.py <N> <jobs.txt> <out log>
A job line: <name> | <python script> <args ..>. A job whose <name>.done exists in runs/ext_review is skipped."""
import pathlib
import shlex
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/ext_review"
n, todo, log = int(sys.argv[1]), [l.split("|", 1) for l in open(sys.argv[2]) if "|" in l], open(sys.argv[3], "a")
run = []
while todo or run:
    while todo and len(run) < n:
        k, c = todo.pop(0)
        k = k.strip()
        if (D / f"{k}.done").exists():
            continue
        p = subprocess.Popen([sys.executable, *shlex.split(c)], cwd=ROOT, stdout=open(D / f"{k}.out", "w"), stderr=subprocess.STDOUT)
        print(time.strftime("%H:%M:%S"), "start", k, "pid", p.pid, file=log, flush=True)
        run.append((k, p, time.time()))
    time.sleep(.3)
    for q in list(run):
        if q[1].poll() is not None or time.time() - q[2] > 1500:
            if q[1].poll() is None:
                q[1].kill()
            run.remove(q)
            print(time.strftime("%H:%M:%S"), "end", q[0], "code", q[1].poll(), round(time.time() - q[2]), "s", file=log, flush=True)
            if q[1].poll() == 0:
                (D / f"{q[0]}.done").write_text("ok")
print("ALL DONE", file=log, flush=True)
