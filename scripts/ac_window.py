"""S-09: which late polls still change the first derailed task? One C-down at each place, one tail per kind of plan.  python scripts/ac_window.py"""
import glob, json
import ac_lib as A
from ac_lib import L, HEAD
E, w, seen = L.Eval(), A.IW(), set()
for g in sorted(glob.glob("runs/fast/pics.2*.jsonl")):
    for l in open(g):
        q = json.loads(l)
        if q["fam"] in L.GOOD and q["fam"] not in seen:
            seen.add(q["fam"]); t = [int(v, 16) for v in q["tail"]]; ln = len(t)
            if not w.to(w.p, w.base, w.inputs(t), ln - 26): continue
            s, res = w.p.save(), {}
            for k in [None] + list(range(ln - 26, ln - 3)):
                u = list(t)
                if k is not None: u[k] |= A.CD << 16
                w.load(w.p, s); w.p.movie(w.inputs(u) + [A.R] * 400); a = w.end(ln, 80)
                if a and a[0]:
                    i, st = E.add(a[1]); res[k and k - ln] = (hex(a[0]), st[:4], E.ev.info(i)[1][:6]); E.d.fe_drop(i)
                else: res[k and k - ln] = a and "other"
            print(q["fam"], "ln", ln, "derail poll", w.p.polls, "index from the end", w.p.polls - HEAD - ln, "base", res[None])
            print("   changes the first task", {k: v and v[:2] for k, v in res.items() if k and v != res[None]}, flush=True)
    if len(seen) == 4: break

