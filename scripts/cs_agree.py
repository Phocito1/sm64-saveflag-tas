"""S-17 step 2: list end and RSP state of known hit tails (runs/rf/hits.*) behind a matching menu head in con12 and con28. Plain core, states (L2), input only.
    RF_HEAD=3.31 python scripts/cs_agree.py <part> <parts> <settings>   -> runs/cs/agree.<head>.<part>.jsonl"""
import glob, json, sys, time
import cs_lib as S
from cs_lib import D, F, L
me, parts = int(sys.argv[1]), int(sys.argv[2]); T = []
for g in sorted(glob.glob("runs/rf/hits.*.jsonl")):
    for i, l in enumerate(open(g)):
        j = json.loads(l)
        if j.get("changed"): T.append((g[-9:-6] + f"_{i}", j["pic"], j["tail"]))
E = L.Eval(); E.ev.add(*L.P_first()); key = S.keyer(E); w = S.Con("cm0"); o = open(D / f"agree.{F.HTAG}.{me}.jsonl", "a")
B = {s: w.base(F.H0, F.HEAD, s) for s in sys.argv[3].split(",")}
for n, (i, pic, t) in enumerate(T):
    if n % parts != me: continue
    r = dict(id=i, pic=pic)
    for s in B:
        w.set(s); a = w.play(B[s], F.H0 + [int(v, 16) for v in t], F.HEAD + len(t) - 2, cap=1, snap=key)
        r[s] = a and dict(end=a["end"], st=a["st"], vi=a["vi"], poll=a["poll"], sizes=a["sizes"])
    o.write(json.dumps(r) + "\n"); o.flush(); print(i, pic, *[(r[s]["end"][-4:], r[s]["st"][:4], r[s]["vi"]) if r[s] else None for s in B], flush=True)