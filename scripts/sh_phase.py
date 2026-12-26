"""S-06: find a save state at the end of the head from which tails give the SAME list ends as from power-on. TOOLING (L2).
    python scripts/sh_phase.py <seconds> <seed> <truth jobs> <truth results>       -> runs/sh/head.<seed>.z (best state), prints scores
Saving and loading flushes the recompiler and shifts the audio timing a little, so states differ in phase."""
import json, pickle, random, sys, time, zlib
import sh_lib as H, n64
from sh_lib import R, HEAD, D
import su_patch2 as SP
secs, seed, jobs, res = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
t0, rng, head = time.time(), random.Random(seed), SP.E[:HEAD]
J = [json.loads(l) for l in open(jobs)]
T = {}
for l in open(res):
    q = json.loads(l)
    T[q["i"]] = q["end"]
ids = sorted(T)
n64.DLL = n64.ROOT / "external/n64headless/libn64.dll"
m = n64.N64()


def run(st, i):
    e = head + [int(v, 16) for v in J[i]["tail"]]
    m.load(st)
    m.movie(e + [R] * 400)
    m.dma_log(True)
    while m.polls < len(e) + 6:
        m.frame()
        for x in m.dma_log(True):
            if x[4]:
                return x[1]


def score(st, most=2):
    ok = bad = 0
    for i in ids:
        if run(st, i) == T[i]:
            ok += 1
        else:
            bad += 1
            if bad > most:
                break
    return ok, bad


m.movie(head + [R] * 400)
pool, at = [], rng.sample(range(300, 4700), 3)
best, n, c = (-1, 0), 0, []
while m.polls < HEAD:
    m.frame()
    if m.vi in at:
        pool.append(m.save())
c.append(m.save())
print("states", [p[0] for p in pool], "truths", len(ids), round(time.time() - t0), flush=True)
while time.time() - t0 < secs:
    if not c:
        src = rng.choice(pool[-6:] + pool[:3])
        m.load(src)
        m.movie(head + [R] * 400)
        stop = rng.randint(src[0] + 1, 4840) if rng.random() < .5 and src[0] < 4800 else None
        while m.polls < HEAD:
            m.frame()
            if m.vi == stop:
                pool.append(m.save())
        c.append(m.save())
    st = c.pop()
    s = score(st, 3 if best[0] < 8 else 2)
    n += 1
    if (s[0], -s[1]) > best:
        best = (s[0], -s[1])
        (D / f"head.{seed}.z").write_bytes(zlib.compress(pickle.dumps(st), 1))
        print(round(time.time() - t0), "candidate", n, "right", s[0], "wrong", s[1], "of", len(ids), flush=True)
        if s[0] == len(ids):
            break
print("RESULT", n, best, flush=True)
