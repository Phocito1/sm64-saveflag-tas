"""Skeptic scheduler, replaces cv_queue.py's pool. Reads runs/cv_review/jobs.txt again before every start (one job per line:
name|movie|lib|rec|exp|stop|knobs) and starts jobs while fewer than runs/cv_review/limit.txt cv_play.py processes are alive.
Counts by log path, so jobs left by the first queue are adopted.   python verify/cv_sched.py"""
import pathlib, subprocess, sys, time
R = pathlib.Path(__file__).resolve().parents[1]
W = R / "runs/cv_review"
PS = "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*cv_play.py*' } | ForEach-Object CommandLine"


def alive():
    t = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True).stdout
    return {pathlib.Path(w.strip('"')).stem for l in t.splitlines() for w in l.split() if w.strip('"').endswith(".txt")}


started = set()
while True:
    run = alive()
    limit = int((W / "limit.txt").read_text())
    todo = 0
    for l in (W / "jobs.txt").read_text().splitlines():
        if not l.strip() or l.startswith("#"):
            continue
        name, *a = l.split("|")
        log = W / f"play/{name}.txt"
        if name in started or name in run or log.exists() and " END " in log.read_text():
            continue
        todo += 1
        if len(run) < limit:
            subprocess.Popen([sys.executable, str(R / "verify/cv_play.py"), a[0], str(log)] + a[1:], stdout=subprocess.DEVNULL, stderr=open(W / "play_err.txt", "a"), creationflags=0x4000 | 0x08000000)
            started.add(name)
            run.add(name)
            print(time.strftime("%H:%M:%S"), "start", name, flush=True)
    if not todo and not run:
        break
    if (W / "stop.txt").exists():
        break
    time.sleep(5)
print("done", flush=True)

