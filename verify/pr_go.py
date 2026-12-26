"""Skeptic queue runner: python verify/pr_go.py <max processes> <jobs.json>   jobs: [[name, [args...]], ...]; logs runs/pr_review/<name>.log. BELOW_NORMAL priority."""
import json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; O = ROOT / "runs/pr_review"; O.mkdir(exist_ok=True)
jobs = json.load(open(sys.argv[2])); run = []
PY = sys._base_executable if hasattr(sys, "_base_executable") else sys.executable
while jobs or run:
    run = [(n, p) for n, p in run if p.poll() is None]
    while jobs and len(run) < int(sys.argv[1]):
        n, a = jobs.pop(0); f = open(O / f"{n}.log", "w")
        p = subprocess.Popen([sys.executable, "-u", *map(str, a)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
        open(O / "pids.txt", "a").write(f"{n} {p.pid} {time.ctime()}\n"); run.append((n, p))
    time.sleep(1)
print("queue done")
