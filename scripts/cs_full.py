"""S-17: play full files from power-on in several settings with scripts/cm_play.py (writes and states blocked), resumable.  python scripts/cs_full.py <processes> <name> <movie> <setting[ phase[ knobs]]> ...   -> runs/cs/full/<name>.<setting>.txt"""
import concurrent.futures as X, pathlib, subprocess, sys
k, name, mv = int(sys.argv[1]), sys.argv[2], sys.argv[3]; D = pathlib.Path("runs/cs/full"); D.mkdir(exist_ok=True)
def run(s):
    o = D / f"{name}.{s.replace(' ', '_').replace(':', '')}.txt"
    if not (o.exists() and o.read_text().rstrip().endswith("END")):
        p = subprocess.run([sys.executable, "scripts/cm_play.py", mv, str(o)] + s.split(), capture_output=True, text=True)
        if p.returncode: return f"== {o.name} ERROR {p.stderr[-300:]}"
    L = o.read_text().splitlines(); keep = [l for l in L if any(w in l for w in ("flags ->", "level -> 34", "LAST", "star -> True", "credits -> True", "STOP", "END"))]
    return "\n".join([f"== {o.name}"] + keep[2:])
with X.ThreadPoolExecutor(k) as ex:
    for f in X.as_completed([ex.submit(run, s) for s in sys.argv[4:]]): print(f.result(), flush=True)