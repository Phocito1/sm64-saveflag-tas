"""One line per replay in runs/cm (cm_play.py logs): writes, freezes or no write, plus the undefined RSP words seen.
    python scripts/cm_table.py"""
import ast, pathlib, re
RUN = pathlib.Path(__file__).resolve().parents[1] / "runs/cm"
for p in sorted(RUN.glob("[ep]*_*.txt")):
    if not re.match(r"(e|p|p2)_", p.name):
        continue
    t = p.read_text()
    if not t.rstrip().endswith("END"):
        print(f"{p.stem:42} unfinished")
        continue
    w = [l for l in t.splitlines() if re.search(r"flags -> (?!00000000|ffffffff)|dbg -> (?!0$)", l)]
    stop = re.search(r"no controller poll since frame (\d+)", t) or re.search(r"vi (\d+) .*SOUND THREAD STOPPED", t)
    star, cred = "star -> True" in t, "credits -> True" in t
    kinds = sorted(k for m in re.findall(r"by kind (\{.*?\})", t) for k in ast.literal_eval(m))
    kinds = sorted(set(kinds))
    n = sum(int(x) for x in re.findall(r"undefined RSP words: (\d+)", t))
    res = "write " + "; ".join(l.split()[1] + " " + l.split(" dbg ", 1)[1][3:] for l in w[:3]) if w else "no write"
    print(f"{p.stem:42} {res}{', star' if star else ''}{', credits' if cred else ''}{', FREEZES at ' + stop[1] if stop else ''}; undefined words {n} {kinds}; last {t.rstrip().splitlines()[-1].split()[1]}")
