"""S-17 step 1: every stored glitch input (runs/cs/stored.jsonl) in con12 and con28, from a state 53 polls before the glitch input starts (made by the same input list from power-on). L2 screening, input only.
    python scripts/cs_replay.py <part> <parts> [settings]   -> runs/cs/replay.<part>.jsonl (resumable)"""
import glob, json, sys, time
import cs_lib as S
from cs_lib import L, D
me, parts = int(sys.argv[1]), int(sys.argv[2]); sets = (sys.argv[3] if len(sys.argv) > 3 else "con12,con28").split(",")
Q = [json.loads(l) for l in open(D / "stored.jsonl")]; AT = 2190
heads = sorted({q["h"] for q in Q}, key=lambda h: -sum(q["h"] == h for q in Q))
had = {(r["id"], r["set"]) for g in glob.glob(str(D / "replay.*.jsonl")) for r in S.done(g)}
E = L.Eval(); E.ev.add(*L.P_first()); key = S.keyer(E)
c = S.Con(sets[0], True); o = open(D / f"replay.{me}.jsonl", "a")
def clean(e):
    """last poll that is not just R held or nothing, after 2243"""
    k = 2243
    for i in range(2243, min(len(e), 2330)):
        if e[i] not in (0, S.R): k = i + 1
    return k
for i, q in enumerate(Q):
    if i % parts != me: continue
    e = [int(v, 16) for v in q["input"]]
    for s in sets:
        if (q["id"], s) in had: continue
        t = time.time(); c.set(s); st = c.base(e, AT); c.set(s)
        a = c.play(st, e[:2420], 2300, limit=60, snap=key)
        o.write(json.dumps(dict(id=q["id"], h=q["h"], set=s, sec=round(time.time() - t, 1), **(a or dict(end=None)))) + "\n"); o.flush()
        if a: print(q["id"], s, a["end"][-4:], a["st"], a["pic"], a["changed"], a["flags"], a["stars"], a["alive"], a["poll"], round(time.time() - t), flush=True)
        else: print(q["id"], s, "no derail", flush=True)