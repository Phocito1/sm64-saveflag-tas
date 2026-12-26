"""New hits of the review's own steering runs (runs/ext_review/steer.*.jsonl, found from save states) played from POWER-ON with a long watch.
    python verify/ext_review_newhits.py <seconds> <parallel>       -> runs/ext_review/new_<seed>_<line>.json / .txt (ext_review_freeze.py log)
Waits for new lines until the time is over. Resumable."""
import glob
import json
import pathlib
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
O, t0, run = ROOT / "runs/ext_review", time.time(), []
while time.time() - t0 < float(sys.argv[1]) or run:
    run = [p for p in run if p.poll() is None]
    if time.time() - t0 < float(sys.argv[1]):
        for g in sorted(glob.glob(str(O / "steer.*.jsonl"))):
            for i, l in enumerate(open(g)):
                if not l.startswith('{"HIT": [[') or not l.endswith("\n") or len(run) >= int(sys.argv[2]):
                    continue
                c = O / f"new_{pathlib.Path(g).stem.split('.')[1]}_{i}.json"
                if c.exists():
                    continue
                c.write_text(l)
                run.append(subprocess.Popen([sys.executable, str(ROOT / "verify/ext_review_freeze.py"), str(c), str(c.with_suffix(".txt")), "5000"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    time.sleep(1)
