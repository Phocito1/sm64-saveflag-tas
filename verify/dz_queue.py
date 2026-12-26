"""Job pool for the S-13/S-14 review. python verify/dz_queue.py <queue.txt> <workers>. One command per line (without python), skipped when its output file (first word after '>') exists.
Children run below normal priority. The pool rereads the file, so lines can be added; it ends when nothing is left or runs/dz_review/STOP exists."""
import pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "runs/dz_review"
q, n, run, done = pathlib.Path(sys.argv[1]), int(sys.argv[2]), [], set()
log = open(D / (q.stem + ".log"), "a")
while True:
    jobs = [l.strip() for l in q.read_text().splitlines() if l.strip() and l.strip() not in done]
    for p, l in run[:]:
        if p.poll() is not None: run.remove((p, l)); print(time.strftime("%H:%M:%S"), "rc", p.returncode, l, file=log, flush=True)
    while jobs and len(run) < n and not (D / "STOP").exists():
        l = jobs.pop(0); done.add(l); cmd, _, out = l.partition(">")
        if out.strip() and (ROOT / out.strip()).exists(): continue
        run.append((subprocess.Popen([sys.executable, *cmd.split()], cwd=ROOT, stdout=log, stderr=log, creationflags=0x4000), l))
    if not run and (not jobs or (D / "STOP").exists()): break
    time.sleep(1)
print("queue done", time.strftime("%H:%M:%S"), file=log)
