"""Work through runs/cm/queue.txt, at most 4 processes at once. One job per line: <output file>|<script and arguments>.
A job whose output exists is skipped, so it can be stopped and started again. New lines may be added while it runs.
Stop file: runs/cm/queue.stop (running jobs finish). Log: runs/cm/queue.log"""
import pathlib, subprocess, sys, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
RUN = ROOT / "runs/cm"
lock, taken = threading.Lock(), set()


def nextjob():
    with lock:
        if (RUN / "queue.stop").exists():
            return None
        for l in (RUN / "queue.txt").read_text().splitlines():
            if "|" not in l or l.startswith("#"):
                continue
            out, cmd = l.split("|", 1)
            if out not in taken and not (ROOT / out).exists():
                taken.add(out)
                return out, cmd.split()
    return None


def work():
    while True:
        j = nextjob()
        if not j:
            return
        t = time.time()
        p = subprocess.run([sys.executable, *j[1]], capture_output=True, text=True, cwd=ROOT)
        with lock, open(RUN / "queue.log", "a") as f:
            print(f"{time.strftime('%H:%M:%S')} {j[0]} exit {p.returncode} {time.time() - t:.0f} s {p.stdout.strip()[-300:]} {p.stderr.strip()[-300:] if p.returncode else ''}", file=f, flush=True)


ts = [threading.Thread(target=work) for _ in range(4)]
[t.start() for t in ts]
[t.join() for t in ts]
