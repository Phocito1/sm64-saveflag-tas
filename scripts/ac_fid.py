"""S-09: is a state in the interpreter build faithful across processes and builds? Compares with the power-on capture runs/ac/cap_B_ii.pkl.  python scripts/ac_fid.py"""
import json, pickle, time, hashlib
import ac_lib as A
from ac_lib import L, HEAD
t = time.time()
w = A.IW()
print("base state", round(time.time() - t), "s, vi", w.base[0], flush=True)
E = L.Eval()
j = json.load(open("runs/fast/po/farm.357_0.json"))
ln = len(j["tail"])
print("tail", ln)
q = pickle.load(open("runs/ac/cap_B_ii.pkl", "rb"))["first"]
i, k = E.add(q["snap"])
print("power-on: vi", q["vi"], "state", k, hex(E.ev.info(i)[0]), f"{E.ev.info(i)[1]}", [hex(x) for x in q["odd"]][:2])
for r in range(2):
    t = time.time()
    print(w.to(w.p, w.base, w.inputs(j["tail"]), ln - 17), "to ln-17", round(time.time() - t, 2))
    s = w.p.save()
    for u in range(2):
        t = time.time(); w.load(w.p, s); t1 = time.time(); w.p.movie(w.inputs(j["tail"]) + [A.R] * 400)
        a = w.end(ln, 60)
        i2, k2 = E.add(a[1])
        print("  state: vi", w.p.vi, k2, hex(a[0]), E.ev.info(i2)[1], "ram equal", a[1][0] == q["snap"][0], "bytes differ", sum(x != y for x, y in zip(a[1][0], q["snap"][0])), "load", round(t1 - t, 3), "all", round(time.time() - t, 2))
t = time.time(); s = w.p.save(); print("save", round(time.time() - t, 3))
t = time.time(); b = w.play(j["tail"]); print("draw build", b["pic"], hex(b["end"]), "vi", b["vi"], b["wr"][:3], b["odd"][:3], "alive", b["alive"], round(time.time() - t, 1), "s")
