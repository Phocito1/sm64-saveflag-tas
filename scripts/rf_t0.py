"""S-12 step 0: speed, base state and agreement of the plain and the drawing console.  python scripts/rf_t0.py <setting>"""
import json, sys, time
import rf_lib as F
from rf_lib import L
s = sys.argv[1]
t = time.time(); w = F.World(s); print(s, "world with base", round(time.time() - t, 1), "s", flush=True)
E = L.Eval(); E.ev.add(*L.P_first())
for src in ("runs/fast/po/farm.357_0.json", "runs/fast/po/farm.374_0.json", "runs/ac/po/h132_0.json"):
    q = json.load(open(src)); tl = q["tail"]
    t = time.time(); a = w.sound(w.base, tl); t1 = time.time() - t
    t = time.time(); b = w.play(tl, long=30); t2 = time.time() - t
    print(src, "plain", F.sound_id(E, a), round(t1, 2), "s; draw", b and (hex(b["end"]), b["pic"], b["flags"], b["stars"], b["alive"], b["vi"], b["wr"][:2]), round(t2, 2), "s", flush=True)
