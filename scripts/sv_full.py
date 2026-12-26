"""S-18: a full file from power-on in the phases of S-16 with scripts/cm_play.py (writes, states and hooks blocked, one fresh process each), resumable.
    python scripts/sv_full.py <processes> <movie> [phases 0,8,...] [stop video frame 6100]   -> runs/sv/full/<name>.<phase>.txt"""
import concurrent.futures as X, pathlib, re, subprocess, sys
k, mv = int(sys.argv[1]), sys.argv[2]; PH = sys.argv[3].split(",") if len(sys.argv) > 3 else "0 8 15 23 30 1435 1443 1450 1458 733 366 1099".split(); stop = sys.argv[4] if len(sys.argv) > 4 else "6100"
D = pathlib.Path("runs/sv/full"); D.mkdir(exist_ok=True); name = pathlib.Path(mv).stem
def run(s):
    o = D / f"{name}.{s}.txt"
    if not (o.exists() and o.read_text().rstrip().endswith("END")):
        p = subprocess.run([sys.executable, "scripts/cm_play.py", mv, str(o), "cm", s, f"stop:{stop}"], capture_output=True, text=True, creationflags=0x4000)
        if p.returncode: return s, False, p.stderr[-300:]
    L = o.read_text().splitlines(); g = lambda w: next((int(re.match(r"vi (\d+)", l)[1]) for l in L if w in l), None)
    a, last, dead, bad = g("level -> 25"), g("LAST INPUT"), g("STOP"), g("undefined"); end = int(re.match(r"vi (\d+)", L[-1])[1])
    return s, bool(a and not dead), dict(debug=g("dbg ->") and next((l.split("dbg -> ")[1] for l in L[2:] if "dbg -> " in l and "dbg -> 0" not in l), None), level25=a, last_input=last, stopped=dead, undefined_words=bad, watched_to=end)
with X.ThreadPoolExecutor(k) as ex: R = [f.result() for f in X.as_completed([ex.submit(run, s) for s in PH])]
for r in sorted(R, key=lambda r: int(r[0])): print(*r)
print("RESULT", name, sum(r[1] for r in R), "of", len(R), flush=True)
