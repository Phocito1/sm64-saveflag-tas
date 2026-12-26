"""S-08: which exit plans really work from the head state? (L2)  python scripts/xh_good.py <seconds> <seed> <part>/<parts>  -> runs/xh/good_<head>.<part>.jsonl"""
import json, random, sys, time
import xh_lib as H
from xh_lib import D, HEAD, FAR
secs, seed, (a, b) = float(sys.argv[1]), int(sys.argv[2]), map(int, sys.argv[3].split("/"))
w, P, t0, ok, n = H.World(), H.plans(), time.time(), 0, 0
random.Random(seed).shuffle(P)
f = open(D / f"good_{H.TAG}.{a}.jsonl", "a")
for pl in P[a::b]:
    if time.time() - t0 > secs:
        break
    n += 1
    w.head()
    t = w.tail(pl, 2260, {}, HEAD + 1)
    f.write(json.dumps(dict(ok=bool(t), z=w.g.t.pos[2], x=w.g.t.pos[0], v=w.g.t.speed, **pl)) + "\n"); f.flush()
    ok += bool(t)
print("RESULT", H.TAG, n, ok, round(time.time() - t0))
