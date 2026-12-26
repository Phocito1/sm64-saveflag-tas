"""Robustness of N-07 with junk I did not select: derail k 0 from power-on, junk forced at the derail (L2), route rebuilt with the author's player,
then the finished movie replayed from power-on with my own ext_review_route.py.
    python verify/ext_review_rebuild.py <name> <address hex> <hex bytes | seed:N>"""
import json
import pathlib
import random
import subprocess
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
name, addr, b = sys.argv[1:4]
b = random.Random(int(b[5:])).randbytes(32).hex() if b.startswith("seed:") else b
O = "runs/ext_review"


def run(*a):
    print("$", *a, flush=True)
    return subprocess.run([sys.executable, *a], cwd=ROOT).returncode


run("scripts/route_start.py", "0", "wet", name, addr, b)
out = f"{O}/rebuilt_{name}.json"
run("scripts/route_play.py", f"grounds_{name}", out, f"junk_{name}.json")
if (ROOT / out).exists():
    run("verify/ext_review_route.py", f"{O}/rebuilt_{name}.txt", out, "file")
    print((ROOT / O / f"rebuilt_{name}.txt").read_text()[-1500:])
(ROOT / f"runs/route/grounds_{name}.state").unlink(missing_ok=True)
