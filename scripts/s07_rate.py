"""S-07: run s07_play.py on every list of a directory, fresh process each, from power-on, input only. python scripts/s07_rate.py <dir> <workers> <watch>  Resumable."""
import pathlib, subprocess, sys, time
d, par, watch = pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
todo, live = [p for p in sorted(d.glob("*.json")) if not p.with_suffix(".txt").exists()], []
while todo or live:
    for q in live[:]:
        if q[0].poll() is not None or time.time() - q[1] > 400:
            q[0].kill()
            live.remove(q)
    while todo and len(live) < par:
        p = todo.pop(0)
        live.append((subprocess.Popen([sys.executable, str(pathlib.Path(__file__).with_name("s07_play.py")), str(p), str(p.with_suffix(".txt")), watch]), time.time()))
    time.sleep(.5)
