"""N-06 step 6 first filter: every new aimed hit of pair_steer.py / pair_farm.py from POWER-ON, one at a time.
    python scripts/pair_check.py <seconds> <parallel>      -> runs/pair/chk_<seed>_<line>.json/.txt (pair_verify.py log), resumable"""
import glob
import json
import pathlib
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D, t0, run = ROOT / "runs/pair", time.time(), []
while time.time() - t0 < float(sys.argv[1]) or run:
    run = [p for p in run if p.poll() is None]
    todo = []
    for g in sorted(glob.glob(str(D / "steer.*.jsonl"))):
        for i, l in enumerate(open(g)):
            if l.startswith('{"HIT": [[') and l.endswith("\n"):
                q = json.loads(l)
                if int(q["flags"], 16) & 0xF0:
                    todo.append((-(q["timer"] or 0), pathlib.Path(g).stem.split(".")[1], i, q))
    for _, s, i, q in sorted(todo, key=lambda x: x[:3]):
        c = D / f"chk_{s}_{i}.json"
        if len(run) < int(sys.argv[2]) and not c.exists() and time.time() - t0 < float(sys.argv[1]):
            c.write_text(json.dumps(q))
            run.append(subprocess.Popen([sys.executable, str(ROOT / "scripts/pair_verify.py"), str(c), "headset", str(c.with_suffix(".txt"))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    time.sleep(1)
