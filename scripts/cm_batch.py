"""Run a list of command lines, at most 4 at once, and skip those whose output file is already there.
    python scripts/cm_batch.py scopes <model> [<model> ...]        model = name of an entry in MODELS
Output: runs/cm/scope_<model>_<id>_<par>.bin and one JSON line each in runs/cm/scopes.jsonl"""
import concurrent.futures as F, pathlib, subprocess, sys, threading
ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = sys.executable
RUN = ROOT / "runs/cm"
MODELS = {"cm": ("cm", "32"), "con12": ("cm", "12"), "con28": ("cm", "28"), "ii": ("cm", "0"), "ii8": ("cm", "2"),
          "cmx": ("cm", "32", "5:5")}
SCOPES = [(1402, p) for p in (0, 1, 2, 3, 5, 6)] + [(419, p) for p in range(3, 15)]
lock = threading.Lock()


def one(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    s = (p.stdout.strip() or "FAILED " + " ".join(map(str, cmd[1:])) + " " + p.stderr.strip()[-300:])
    with lock:
        print(s, flush=True)
        with open(RUN / "scopes.jsonl", "a") as f:
            f.write(s + "\n")


jobs = []
for name in sys.argv[2:]:
    d, ai, *kv = MODELS[name]
    for t, p in SCOPES:
        out = RUN / f"scope_{name}_{t}_{p:x}.bin"
        if not out.exists():
            jobs.append([PY, "scripts/cm_scope.py", d, ai, str(t), f"{p:x}", str(out), *kv])
with F.ThreadPoolExecutor(4) as ex:
    list(ex.map(one, jobs))
