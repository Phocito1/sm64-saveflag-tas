"""S-09: at which polls is a state exact?  python scripts/ac_treetest2.py"""
import json
import ac_lib as A
from ac_lib import L, HEAD
E, w = L.Eval(), A.IW()
q = [json.loads(l) for l in open("runs/ac/known_6859.jsonl")][8]
t = q["tail"]; ln = len(t); p = w.p; mv = w.inputs(t) + [A.R] * 400
def key(a):
    if not a or not a[0]: return None
    i, k = E.add(a[1]); h = E.ev.info(i)[1]; E.d.fe_drop(i); return hex(a[0]), h
w.to(p, w.base, w.inputs(t), 3); print("direct", key(w.end(ln, 200)))
for k in range(ln - 20, ln - 5):
    w.to(p, w.base, w.inputs(t), k); s = p.save(); a = key(w.end(ln, 100))
    w.load(p, s); p.movie(mv); b = key(w.end(ln, 100))
    print("k", ln - k, "going on after save", a, "after load", b, flush=True)
print("chains of states")
for ks in ([-16, -15], [-16, -14], [-16, -15, -14, -13], [-12, -11, -10, -9]):
    w.to(p, w.base, w.inputs(t), ln + ks[0]); s = p.save()
    for k in ks[1:]:
        w.load(p, s); p.movie(mv)
        while p.polls < HEAD + ln + k: p.frame()
        s = p.save()
    w.load(p, s); p.movie(mv); print(ks, key(w.end(ln, 100)), flush=True)
