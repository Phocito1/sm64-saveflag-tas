"""S-06: change the inputs after the write, from POWER-ON in fresh processes (input only). For key hits that hold from power-on but then stand still.
    python scripts/sh_poafter.py <seconds> <parallel> <po json> [po json ..]      -> runs/sh/po/<name>_v<n>.json/.txt; stops at the first variant that goes on"""
import json, pathlib, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import random
secs, t0, R = float(sys.argv[1]), time.time(), 0x00100000
CC = [0x00080000, 0x00040000, 0x00020000, 0x00010000]
V = [{55: c | R} for c in CC] + [{55: 0}, {54: 0}, {56: 0}] + [{56: c | R} for c in CC] + [{55: c | R, 57: c | R} for c in CC[:2]] + [{54: c | R} for c in CC]
rng = random.Random(1)
for _ in range(60):
    V.append({i: (0 if rng.random() < .3 else R) | rng.choice([0] + CC * 2) for i in range(54, 62) if rng.random() < .5})
done = set()


def one(a):
    n, v, f = a
    if time.time() - t0 > secs or f in done:
        return
    j = json.loads(f.read_text())
    t = j["tail"] + [f"{R:08x}"] * 8
    for i, x in v.items():
        t[i] = f"{x:08x}"
    j["tail"], j["after"] = t, {i: f"{x:08x}" for i, x in v.items()}
    c = f.with_name(f"{f.stem}_v{n}.json")
    if not c.with_suffix(".txt").exists():
        c.write_text(json.dumps(j))
        subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("sh_check.py")), "one", str(c), str(c.with_suffix(".txt")), "400"], timeout=200)
    r = json.loads(c.with_suffix(".txt").read_text().split("RESULT ", 1)[1].splitlines()[0])
    print(round(time.time() - t0), c.stem, j["after"], "key", r["key"], r["flags"], "alive", r["alive"], "gap", r["gap"], [o[0] for o in r["odd"][:3]], r["levels"][-1], flush=True)
    if r["key"] and r["alive"]:
        done.add(f)
        print("GOES ON FROM POWER-ON", c, flush=True)


with ThreadPoolExecutor(int(sys.argv[2])) as X:
    list(X.map(one, [(n, v, f) for n, v in enumerate(V) for f in map(pathlib.Path, sys.argv[3:])]))