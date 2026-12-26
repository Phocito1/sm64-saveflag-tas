"""N-06: chance level and details of an arm.   python scripts/pair_score2.py <arm>
Chance = agreement when the predictions are shuffled among the pairs. 'needs sound' = the address changes when the accumulators or vector registers are changed."""
import collections
import ctypes as C
import json
import random
import sys
import pair_lib as P
P.DLL = "external/pair/pair_eval2.dll"
from pair_test import D, jobs

arm = sys.argv[1]
ev, Q, J = P.Eval(), jobs(f"{arm}_pred.jsonl"), jobs(f"{arm}_pairs.jsonl")
rows = []
for k, q in Q.items():
    f = D / f"{arm}_pairs" / f"{k}.pkl"
    if not f.exists():
        continue
    r = P.Rec(ev, f)
    if not r.derail or not q["usable"]:
        rows.append((k, None, None, None, None, 0, 0))
        continue
    real, pred = [tuple(w) for w in r.rwr[:1]], [tuple(w) for w in q["wr"][:1]]
    dep = False
    if real and r.id >= 0:
        for s in (0x00010000, 0x00230000):
            ev.d.pe_bump(r.id, C.c_int64(s))
            dep |= [tuple(x) for x in ev.eval(r.id, r.fb)[0][:1]] != real
            ev.d.pe_bump(r.id, C.c_int64(-s))
    rows.append((k, r.rend, q["end"], real, pred, dep, r.frozen))
ok = [r for r in rows if r[3] is not None]
hit = lambda a, b: a == b
print(arm, "pairs", len(rows), "scored", len(ok), "first write right", sum(hit(r[3], r[4]) for r in ok), "list end right", sum(r[1] == r[2] for r in ok),
      "distinct real outcomes", len({(r[1], str(r[3])) for r in ok}))
rng, c, ce = random.Random(1), 0, 0
for _ in range(2000):
    a, b = rng.sample(ok, 2)
    c += a[3] == b[4]
    ce += a[1] == b[2]
print("chance level: first write", c / 2000, "list end", ce / 2000)
T = collections.defaultdict(lambda: [0, 0])
for r in ok:
    a = r[3][0][0] if r[3] else None
    kind = ("no write" if a is None else "address needs accumulators" if r[5] else "address without accumulators") + ("" if a is None else ", 0x8000-4MB" if 0x8000 <= a < 0x400000 else ", elsewhere")
    T[kind][0] += 1
    T[kind][1] += r[3] == r[4]
for k, v in sorted(T.items()):
    print("  ", k, "right", v[1], "of", v[0])
e = [r for r in ok if r[1] == r[2]]
print("with the right list end:", len(e), "first write right", sum(r[3] == r[4] for r in e))
for r in ok:
    if r[3] != r[4] and r[1] == r[2]:
        print("   wrong write at right end:", r[0], [hex(x) for x in r[3][0]] if r[3] else [], [hex(x) for x in r[4][0]] if r[4] else [], "needs acc" if r[5] else "")
