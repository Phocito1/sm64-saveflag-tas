"""S-06: late C-button patterns tried directly from POWER-ON (input only, fresh process each), because a save state gives another list end for the tails that go on.
    python scripts/sh_podirect.py <seconds> <parallel> <seed> <json with tail> ..    -> runs/sh/po/d<seed>_<n>.json/.txt"""
import json, pathlib, random, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
secs, par, seed, t0 = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), time.time()
rng, D = random.Random(seed), pathlib.Path(__file__).resolve().parents[1] / "runs/sh/po"
SRC = [json.load(open(p)) for p in sys.argv[4:]]


def todo():
    for n in range(500):
        j = dict(SRC[n % len(SRC)])
        t = [int(v, 16) for v in j["tail"]]
        for i in range(36, len(t)):                          # drop the old late C buttons, then set new ones, as sh_steer2.py does
            if i <= 54 and t[i] & 0xF0000:
                t[i] &= ~0xF0000
        ln = 61
        q = ln - 16 + rng.randint(0, 6)
        rich = rng.random() < .3
        while q <= ln - 7:
            t[q] |= (rng.choice((4, 4, 2, 1)) if rich else 4) << 16
            q += rng.randint(2, 8)
        j["tail"] = [f"{v:08x}" for v in t]
        yield n, j


def one(a):
    n, j = a
    c = D / f"d{seed}_{n}.json"
    if time.time() - t0 > secs:
        return
    if not c.with_suffix(".txt").exists():
        c.write_text(json.dumps(j))
        subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("sh_check.py")), "one", str(c), str(c.with_suffix(".txt")), "260"], timeout=240)
    r = json.loads(c.with_suffix(".txt").read_text().split("RESULT ", 1)[1].splitlines()[0])
    print(round(time.time() - t0), c.stem, "KEY" if r["key"] else "", r["flags"], "ALIVE" if r["alive"] else "dead", "gap", r["gap"], [o[0] for o in r["odd"][:3]], r["levels"][-1], flush=True)


with ThreadPoolExecutor(par) as X:
    list(X.map(one, todo()))
