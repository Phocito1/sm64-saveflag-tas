"""S-05: input lists for the plans of su_multi.py, one head (SU_BASE) per process. TOOLING: the stick is aimed from a save state of an input-only run; the lists are input only.
    python scripts/su_make.py <plans.jsonl,..> <head dir> <last bad poll> <count> <seed> <dir> <name>      makes about count lists spread over the heads (starts itself once per head)
    python scripts/su_make.py show ...                                                                      same, prints Mario frame by frame"""
import collections
import json
import os
import pathlib
import random
import subprocess
import sys

show = sys.argv[1] == "show"
a = [v for v in sys.argv[1:] if v != "show"]
files, heads, last, count, seed, out, name = a[0].split(","), pathlib.Path(a[1]), int(a[2]) - 53, int(a[3]), int(a[4]), pathlib.Path(a[5]), a[6]
if "SU_BASE" not in os.environ:
    by = collections.defaultdict(list)
    for p in files:
        for l in open(p):
            if l.endswith("\n"):
                for q in json.loads(l)["plans"]:
                    if q["bad"] <= last:
                        by[q["base"]].append(q)
    print("heads", len(by), "plans", {k: len(v) for k, v in by.items()})
    out.mkdir(parents=True, exist_ok=True)
    rng, got = random.Random(seed), 0
    ks = sorted(by)
    rng.shuffle(ks)
    ks = ks[:int(os.environ.get('SU_HEADS', 6))]
    for i, k in enumerate(ks):
        tmp = out / f"plans_{name}_{i}.list"
        tmp.write_text(json.dumps(by[k]))
        want = -(-(count - got) // (len(ks) - i))
        env = dict(os.environ, SU_BASE=str((heads / k)).replace("\\", "/"))
        r = subprocess.run([sys.executable, __file__] + (["show"] if show else []) + [str(tmp), str(heads), a[2], str(want), str(seed * 100 + i), str(out), name], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        got += r.stdout.count("made one")
        print(k, r.stdout[-6000 if show else -300:], r.stderr[-400:] if r.returncode else "", flush=True)
    sys.exit()

import su_patch2 as P  # noqa: E402
from su_gen3 import Gen3, F, R, B  # noqa: E402
from n64 import CL, CR  # noqa: E402
plans, rng, g, k, tried, BASE = json.load(open(files[0])), random.Random(seed), Gen3(), 0, 0, P.B["base"]
while k < count and tried < 5 * count:
    tried += 1
    pl = rng.choice(plans)
    r0, cam, q = rng.randint(BASE + 12, pl["p"] - 8), {}, BASE + rng.randint(2, 8)
    while q < r0:
        cam[q] = rng.choice((CL, CR))
        q += rng.randint(2, 9)
    tail = None
    try:
        g.show = show
        g.prefix(pl, r0, cam)
        g.show = show
        if show:
            print({a: b for a, b in pl.items() if k != "signs"}, "r0", r0, "cam", cam)
        tail = g.branch(pl, 0)
        for i in range(5 if show and tail else 0):
            g.go(R | (B if i == 0 else 0))
    except RuntimeError as x:
        print("failed", x)
    if not tail:
        print("missed")
        continue
    e = g.e[:F.BASE + F.SHIFT] + [int(v, 16) for v in tail]
    n = f"{name}_{seed}_{k}"
    json.dump(dict(name=n, head=F.BASE + F.SHIFT, base=os.environ["SU_BASE"], plan=pl, r0=r0, kick=0, cam=cam, polls=len(e), input=[f"{v:08x}" for v in e]), open(out / f"{n}.json", "w"))
    k += 1
    print("made one")


