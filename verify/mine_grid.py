"""Robustness table for run files, from power-on with controller input only (verify/cv_play.py, a fresh process per case).
Two tests: 15 sound clock positions spread over one stereo frame in the console sound model cm, and 11 differences between the two console crystals
(-30 to +30 ppm) in the reviewer's own sound unit cv. Finished cases are read from the logs, so the script can be stopped and started again.
    python verify/mine_grid.py <out folder> <stop vi> <workers> <good: level25 | flags> <movie.json> [movie.json ...]"""
import concurrent.futures as F, pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]
out, stop, workers, good, movies = pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5:]
GRID = (0, 100, 200, 300, 366, 450, 550, 650, 733, 850, 950, 1099, 1200, 1300, 1400)
PPM = (-30, -20, -15, -10, -5, 0, 5, 10, 15, 20, 30)
out.mkdir(parents=True, exist_ok=True)
CASE = [("cm", p, "n64headless_cm", f"3:32,5:5,4:{p}") for p in GRID] + [("cv", p, "n64headless_cv", f"4:{round(48.681818 * p)}") for p in PPM]


def go(j):
    mv, (kind, p, lib, knobs) = j
    log = out / f"{pathlib.Path(mv).stem}.{kind}_{p}.txt"
    if not log.exists() or " END " not in log.read_text():
        subprocess.run([sys.executable, str(R / "verify/cv_play.py"), mv, str(log), lib, "0", "0", stop, knobs], check=True, capture_output=True)
    t = log.read_text().strip()
    e = t.splitlines()[-1]
    ok = " END " in e and "FREEZE" not in e and "LAST INPUT" in t and (" level 25 " in e if good == "level25" else "flags 2021fff0" in e)
    return mv, kind, p, ok


with F.ThreadPoolExecutor(workers) as x:
    res = list(x.map(go, [(mv, c) for mv in movies for c in CASE]))
for mv in movies:
    for kind, n in (("cm", "sound clock positions"), ("cv", "crystal differences, ppm")):
        q = [(p, ok) for m, k, p, ok in res if m == mv and k == kind]
        print(pathlib.Path(mv).stem, n, sum(ok for _, ok in q), "of", len(q), "| misses", [p for p, ok in q if not ok], flush=True)
