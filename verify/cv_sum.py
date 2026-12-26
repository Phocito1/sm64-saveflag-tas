"""Skeptic: one line per own play.   python verify/cv_sum.py"""
import pathlib, re
P = pathlib.Path(__file__).resolve().parents[1] / "runs/cv_review/play"
for p in sorted(P.glob("*.txt")):
    t = p.read_text()
    if " END " not in t:
        print(f"{p.stem:34} running, {t.splitlines()[-1].split()[1]}")
        continue
    g = lambda r: (re.search(r, t, re.M) or [0, "-"])[1]
    fl = [x for x in re.findall(r"flags -> ([0-9a-f]{8})", t) if x not in ("00000000", "ffffffff")]
    un = g(r"unmapped RCP space (\d+)")
    print(f"{p.stem:34} flags {','.join(fl) or 'none':9} menu {g(r'menu -> ([1-9]\d*)')} last {g(r'^vi (\d+) .*LAST INPUT'):>5} star {g(r'^vi (\d+) .*star -> True'):>5} credits {g(r'^vi (\d+) .*credits -> (?!00000000)'):>5} sound {g(r'sound mode (\d)')} unmapped {un} END {g(r' END (.*)')} (vi {t.splitlines()[-1].split()[1]})")
