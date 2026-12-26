"""S-09: do the sounds of the pattern tree (many states in a row) agree with one play from the base state?  python scripts/ac_treetest.py"""
import json, random
import ac_lib as A
from ac_lib import L
E, w = L.Eval(), A.IW()
q = [json.loads(l) for l in open("runs/ac/known_6859.jsonl")][8]
t = q["tail"]; ln = len(t); got = []
def key(a):
    if not a or not a[0]: return None
    i, k = E.add(a[1]); h = E.ev.info(i)[1]; E.d.fe_drop(i); return hex(a[0]), k, h
A.tree(w, t, ln - 16, ln - 7, lambda pat, t2, a: got.append((pat, list(t2), key(a))) and False, most=24, rng=random.Random(3))
for pat, t2, k in got:
    w.to(w.p, w.base, w.inputs(t2), ln - 5 - 10)
    d = key(w.end(ln, 60))
    w.to(w.p, w.base, w.inputs(t2), ln - 9); s = w.p.save(); w.load(w.p, s); w.p.movie(w.inputs(t2) + [A.R] * 400)
    d2 = key(w.end(ln, 60))
    print(pat, "tree", k, "direct", d, "one state at ln-9", d2, "SAME" if k == d else "DIFFERENT", d == d2, flush=True)
