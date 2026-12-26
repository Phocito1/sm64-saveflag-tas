"""S-18: keep one sv_guide.py running (the drawing console dies now and then), new seed each time.  python scripts/sv_loop.py <seconds> <first seed>"""
import subprocess, sys, time, pathlib
t0, secs, s = time.time(), float(sys.argv[1]), int(sys.argv[2]); L = pathlib.Path("runs/sv/log")
while time.time() - t0 < secs - 30:
    with open(L / f"guide.{s}.log", "w") as f: subprocess.run([sys.executable, "scripts/sv_guide.py", str(secs - (time.time() - t0)), str(s)], stdout=f, stderr=f, creationflags=0x4000)
    s += 1
