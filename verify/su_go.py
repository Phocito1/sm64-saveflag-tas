"""Skeptic queue for S-18 / S-19: python verify/su_go.py <max processes> <jobs file>. One line per job: name | arguments of su_play.py after the out file, movie first. New lines are picked up while it runs; finished jobs are skipped.
BELOW_NORMAL priority, out in runs/su_review/<name>.json, ids in runs/su_review/pids.txt. Ends when nothing is left and the file 'closed' exists, or by itself when idle for 20 minutes."""
import os, pathlib, subprocess, sys, time
R = pathlib.Path(__file__).resolve().parents[1]; O = R / "runs/su_review"; O.mkdir(exist_ok=True)
PY = getattr(sys, "_base_executable", sys.executable)      # the real python, so that one job is one process
env = dict(os.environ, PYTHONPATH="")
run, started, idle = [], set(), time.time()
(O / "pids.txt").open("a").write(f"queue {os.getpid()} {time.ctime()}\n")
while True:
    run = [q for q in run if q[1].poll() is None]
    todo = []
    for l in open(sys.argv[2]):
        if "|" in l:
            n, a = l.split("|"); n = n.strip()
            if n not in started and not (O / f"{n}.json").exists(): todo.append((n, a.split()))
    if run or todo: idle = time.time()
    while todo and len(run) < int(sys.argv[1]):
        n, a = todo.pop(0); started.add(n)
        p = subprocess.Popen([PY, "-u", "verify/su_play.py", a[0], f"runs/su_review/{n}.json", *a[1:]], cwd=R, env=env, stdout=open(O / "log.txt", "a"), stderr=open(O / "err.txt", "a"), creationflags=0x4000)
        (O / "pids.txt").open("a").write(f"{n} {p.pid} {time.ctime()}\n"); run.append((n, p))
    if not run and not todo and ((O / "closed").exists() or time.time() - idle > 1200): break
    time.sleep(1)
print("queue done")
