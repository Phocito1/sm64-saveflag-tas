"""S-20: pc_code.py first ran with an alive limit of 24 VI. A normal level load freezes the global timer longer, so a play with NOTHING written also read "L18-16 stops" (list ctl). Those labels are void.
Old logs -> runs/pc/void24/. list.v = everything of k, n, u that was not "L18 stops"; list.x = a fixed-seed sample of 400 of the "L18 stops" (are they real?)."""
from pc_lib import *
import random
V = D / "void24"; V.mkdir(exist_ok=True); a, b = {}, {}
for n in "knu":
    for g in sorted(D.glob(f"code.{n}.*.jsonl")): g.rename(V / g.name)
    for g in sorted(V.glob(f"code.{n}.*.jsonl")):
        for l in open(g):
            try: j = json.loads(l)
            except ValueError: continue
            (b if j["out"] == "L18 stops" else a)[tuple(j["w"])] = n
B = sorted(b); random.Random(20).shuffle(B); json.dump([list(k) for k in a], open(D / "list.v.json", "w")); json.dump([list(k) for k in B[:400]], open(D / "list.x.json", "w")); print("again", len(a), "stops in VCUtM", len(b), "sample", min(400, len(B)))
