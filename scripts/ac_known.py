"""S-09: known inputs of S-01 for one picture in the INTERPRETER build: which list end and state do they give? From the state at poll 2248 (exact in this build).  python scripts/ac_known.py <picture> <out.jsonl>"""
import glob, json, sys, collections
import ac_lib as A
from ac_lib import L, D
pic, out = sys.argv[1], open(sys.argv[2], "a")
E, w, seen = L.Eval(), A.IW(), set()
E.ev.add(*L.P_first())
for g in sorted(glob.glob("runs/fast/farm.*.jsonl")):
    for l in open(g):
        if l.startswith('{"HIT"') and l.endswith("\n"):
            q = json.loads(l)
            if q["pic"] != pic or str(q["tail"]) in seen: continue
            seen.add(str(q["tail"]))
            t = [int(v, 16) for v in q["tail"]]; ln = len(t)
            late = [ln - i for i, v in enumerate(t) if v >> 16 & 4 and i > ln - 20]
            if not w.to(w.p, w.base, w.inputs(t), ln - 17): print("stopped"); continue
            a = w.end(ln, 60)
            k = E.add(a[1])[1] if a and a[0] else None
            r = dict(src=g, rr_end=q["end"], ii_end=a and hex(a[0]), st=k, early=q["plan"]["plan"]["early"], late=q["plan"]["plan"]["late"], C=late, v=q["plan"]["plan"]["v"])
            print(r, flush=True); out.write(json.dumps(dict(**r, plan=q["plan"], tail=q["tail"])) + "\n"); out.flush()
