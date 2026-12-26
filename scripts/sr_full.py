"""S-19: play a full file from power-on in the phases of S-16 with scripts/cm_play.py (writes, states and hooks blocked), a few at a time, resumable.
    python scripts/sr_full.py <processes> <movie json> [phase,phase | all] [model cm]     -> runs/sr/full/<name>.<model>_<phase>.txt"""
import concurrent.futures as X, pathlib, subprocess, sys
from sr_bases import PH
k, mv = int(sys.argv[1]), sys.argv[2]; model = sys.argv[4] if len(sys.argv) > 4 else "cm"; P = [p[2:] for p in PH] if len(sys.argv) < 4 or sys.argv[3] == "all" else sys.argv[3].split(","); D = pathlib.Path("runs/sr/full"); D.mkdir(exist_ok=True); name = pathlib.Path(mv).stem


def run(p):
    o = D / f"{name}.{model}_{p}.txt"
    if not (o.exists() and o.read_text().rstrip().endswith("END")):
        q = subprocess.run([sys.executable, "scripts/cm_play.py", mv, str(o), model, p], capture_output=True, text=True, creationflags=0x4000)
        if q.returncode: return p, False, q.stderr[-300:]
    T = o.read_text().splitlines(); lv = next((l for l in T if "level -> 25" in l), None); last = next((l for l in T if "LAST INPUT" in l), ""); dbg = next((l for l in T if "dbg ->" in l and "-> 0" not in l), ""); end = T[-1]; stop = any("STOP" in l for l in T)
    ok = bool(lv) and " level 25 " in end and not stop
    return p, ok, " | ".join([dbg[:16], last[:16], "level 25: " + (lv or "never")[:16], "end " + end[:32], "STOPS" if stop else "goes on"])


good = 0
with X.ThreadPoolExecutor(k) as ex:
    for f in X.as_completed([ex.submit(run, p) for p in P]): p, ok, t = f.result(); good += ok; print(model, p, "THE END" if ok else "no", t, flush=True)
print("RESULT", mv, model, good, "of", len(P))
