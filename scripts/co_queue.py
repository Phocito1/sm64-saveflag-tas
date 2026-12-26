"""S-14: job queue of this track. Runs the given command lines (one per line of a text file), at most N at once. python scripts/co_queue.py <file> <N>. Lines can be added while it runs."""
import subprocess, sys, time, pathlib
f, n = pathlib.Path(sys.argv[1]), int(sys.argv[2]); done, live = 0, []
while True:
    L = [x for x in f.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    live = [p for p in live if p.poll() is None]
    if len(live) < n and done < len(L):
        c = L[done]; done += 1; print(time.strftime("%H:%M"), c, flush=True)
        live.append(subprocess.Popen([sys.executable] + c.split(), stdout=open("runs/co/queue.out", "a"), stderr=subprocess.STDOUT))
    elif not live and done >= len(L): break
    time.sleep(1)
