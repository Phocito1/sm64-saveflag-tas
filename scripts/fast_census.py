"""S-01 step 1: which plans have a harmless second task? Many different plans, few sounds each. SEARCH ONLY (states, L2).
    python scripts/fast_census.py <seconds> <seed> <out jsonl>          random plans
    python scripts/fast_census.py pairs <A|B> <out jsonl>               replays runs/pair/<arm>_pairs.jsonl, to compare with the power-on survival of runs/ext_review/surv_*.jsonl"""
import json, random, sys, time
import fast_lib as L
from pair_late import press
from fast_plans import wanted
FILT = sys.argv[4] if len(sys.argv) > 4 else "all"
w = L.World(); g, F = w.g, L.F
out = open(sys.argv[3], "a")
def put(a, **k):
    if a: a.pop("fb"); a.pop("snap")
    out.write(json.dumps(dict(k, **(a or {"none": 1}))) + "\n"); out.flush()
if sys.argv[1] == "pairs":
    for l in open(f"runs/pair/{sys.argv[2]}_pairs.jsonl"):
        j = json.loads(l); put(w.play(g.s[0], j["tail"]), name=j["name"])
    sys.exit()
secs, rng, t0 = float(sys.argv[1]), random.Random(int(sys.argv[2])), time.time()
while time.time() - t0 < secs:
    c = list(F.plans(rng, rng.choice((2224, 2226, 2228, 2230, 2232, 2234, 2236))))
    if not c: continue
    kinds = {}
    for pl in c:
        if wanted(pl, FILT, rng): kinds.setdefault((pl["yaw1"], pl["n2"], round(pl["xs"][1], -4)), pl)
    c = rng.sample(list(kinds.values()), min(3, len(kinds)))
    r0, pre = rng.randint(2193, 2225), None
    for pl in c:
        try:
            if pre is None: g.prefix(pl, r0); pre = g.t.save()
            else: g.t.load(pre)
            tail = g.branch(pl, 0 if pl["xs"][1] <= -79900 else 1)
        except RuntimeError: tail = None
        if tail is None: continue
        inf = dict(p=pl["p"], xs=pl["xs"], n1=pl["n1"], n2=pl["n2"], v=round(pl["v"]))
        a = w.play(None, tail); put(a, **inf, late=[])
        if not a: continue
        st = w.state_at(tail, len(tail) - 14)
        for s in ([len(tail) - 13], [len(tail) - 11], [len(tail) - 12, len(tail) - 9]): put(w.play(st, press(tail, s)), **inf, late=s)
print("RESULT", round(time.time() - t0), w.n)
