"""S-11: which plan of the pool gives the camera place of a drawn picture?  python scripts/ss_find.py <picture>"""
import sys, json, glob, struct
import sh_lib as H
from sh_lib import L, D
from sh_render import LK
from ss_face import Face
O = L.P.ROOT / "runs/ss"; w = H.World("none"); F = Face(w); K = [q for v in H.pool().values() for q in v]; seen, out = {}, []
j = next(j for g in glob.glob(str(O / "live.*.jsonl")) for l in open(g) if (j := json.loads(l))["pic"] == sys.argv[1]); cam = {int(a): b for a, b in j["cam"].items()}; P = bytes.fromhex(j["P"])
for pl in K:
    k = str((sorted(pl["signs"].items()), pl["early"]))
    if k in seen: continue
    g = w.g; g.t.load(g.s); g.start = len(g.t.log); w.leg(pl, 9999, cam, H.BASE, j["r0"] - 1); p = w.plain.read(LK + 0xC, 12); seen[k] = p
    if p != P: continue
    for f, t in F.make(pl, j["r0"], cam)[:1]:
        a = w.play(w.tail_state(t, len(t) - 17), t, cap=1); print("plan", pl["signs"], pl["early"], pl["late"], pl["yaw2"], pl["v"], a and a["pic"], a and a["pic"] == j["pic"], flush=True)
        if a and a["pic"] == j["pic"]: out.append(dict(plan=pl, f=f)); json.dump(out, open(O / f"find.{j['pic']}.json", "w"))
print("plans tried", len(seen), "different places", len(set(seen.values())), "right", len(out))
