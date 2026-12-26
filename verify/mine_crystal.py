"""Main session: a run in the skeptic's own sound unit (n64headless_cv, stock CPU freeze) with the two console crystals set apart, and with 8 MB.
    python verify/mine_crystal.py <movie.json> <out folder> <stop vi> [workers]
Controller input from power-on only (verify/cv_play.py). Prints one line per case."""
import concurrent.futures as F, pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]
mv, out, stop = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
out.mkdir(parents=True, exist_ok=True)
PPM = (0, 5, -5, 10, -10, 15, -15, 20, -20, 30, -30)
J = [(f"ppm{p:+d}", "0", f"4:{round(48.681818 * p)}") for p in PPM] + [("8MB", "1", "4:0")]


def go(j):
    n, exp, k = j
    log = out / f"{n}.txt"
    if not log.exists() or " END " not in log.read_text():
        subprocess.run([sys.executable, str(R / "verify/cv_play.py"), mv, str(log), "n64headless_cv", "0", exp, stop, k], check=True, capture_output=True)
    t = log.read_text()
    lv = re.findall(r"^vi (\d+) .*level -> (\d+)", t, re.M)
    menu = re.findall(r"^vi (\d+) .*menu -> (\d+)", t, re.M)
    fl = re.findall(r"^vi (\d+) .*flags -> (\w+)", t, re.M)
    print(n, "| last levels", lv[-2:], "| menu byte", menu[-2:], "| flags", fl[-1], "|", re.search(r"unmapped RCP space (\d+)", t)[0], "|", re.search(r"LAST INPUT", t) and "last input reached", "|", t.strip().splitlines()[-1][-40:], flush=True)


with F.ThreadPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 6) as x:
    list(x.map(go, J))
