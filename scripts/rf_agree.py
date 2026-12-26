"""S-12 step 1: do list end and RSP state agree between the settings? The same stored movements of S-01 behind one head in one setting, from the base state of that setting (L2).
    RF_HEAD=2.6 python scripts/rf_agree.py <setting> <count> <seed>     -> runs/rf/agree.<head>.<setting>.<seed>.jsonl"""
import glob, json, random, sys, time
import rf_lib as F
from rf_lib import L
s, cnt, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rows = []
for g in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            q = json.loads(l)
            if q["fam"] in L.GOOD:
                rows.append(q)
random.Random(seed).shuffle(rows)
kn = [tuple(k.split("=")) for k in sys.argv[4].split(",")] if len(sys.argv) > 4 else []
w, E = F.World(s, knobs=kn), L.Eval()
E.ev.add(*L.P_first())
print("base ready", w.base[0], flush=True)
f = open(F.D / f"agree.{F.HTAG}.{s}{''.join(a + b for a, b in kn)}.{seed}.jsonl", "a")
for q in rows[:cnt]:
    t = time.time()
    a = w.sound(w.base, q["tail"])
    k = F.sound_id(E, a)
    f.write(json.dumps(dict(pic=q["pic"], fam=q["fam"], old=hex(q["end"]), s=k, vi=w.p.vi, sec=round(time.time() - t, 1))) + "\n"); f.flush()
print("RESULT done", flush=True)
