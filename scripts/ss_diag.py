"""S-11 diagnosis: does the real play of a drawn place reach the same camera place and picture?  python scripts/ss_diag.py <picture>"""
import sys, json, glob, struct, collections, random
import sh_lib as H
from sh_lib import L, D
from sh_render import Quick, LK
O = L.P.ROOT / "runs/ss"
w = H.World("none"); print("ready", flush=True)
ROWS = [json.loads(l) for l in open(D / "pics.31.jsonl")]
def templates(s):
    kinds, used, T = {}, set(), []
    for q in ROWS:
        if q["pic"] != "3596a469": kinds.setdefault((q["plan"]["yaw2"], q["plan"]["v"]), q)
    for y in sorted({k[0] for k in kinds}):
        z = [k for k in sorted(kinds) if k[0] == y]; q = kinds[z[s * 7 % len(z)]]; pl = q["plan"]
        if (pl["yaw2"], round(pl["v"] / 40)) not in used and len(T) < 2: used.add((pl["yaw2"], round(pl["v"] / 40))); T.append(q)
    return T
f3 = lambda b: [round(v, 4) for v in struct.unpack(">3f", b)]
rows = [json.loads(l) for g in glob.glob(str(O / "live.*.jsonl")) for l in open(g)]
K = [q for v in H.pool().values() for q in v]
for j in rows:
    if j["pic"] not in sys.argv[1].split(","): continue
    s = int(j["file"].split(".")[1]); T = templates(s); q = T[j["tpl"]]; cam = {int(a): b for a, b in j["cam"].items()}
    print(j["pic"], "drawn at", f3(bytes.fromhex(j["P"])), "r0", j["r0"], cam, "tpl", j["tpl"], q["plan"]["yaw2"], q["plan"]["v"], flush=True)
    for d in (0, -1, 1):
        pl = dict(q["plan"]); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
        x = w.make(pl, j["r0"] + d, 0, cam)
        if not x: print("make failed"); continue
        a = w.play(w.plain.save(), x[0], cap=1); w.plain.load(w.tail_state(x[0], len(x[0]) - 12)); print("  real, r0", d, a and a["pic"], f3(w.plain.read(LK + 0x0C, 12)), flush=True)
    for pl in random.Random(1).sample(K, 4):
        g = w.g; g.t.load(g.s); g.start = len(g.t.log); w.leg(pl, 9999, cam, H.BASE, j["r0"]); print("  walk of another plan at r0", f3(w.plain.read(LK + 0x0C, 12)), flush=True)
    for i, t in enumerate(T):
        r = Quick(w, t["tail"]); s = r.many([bytes.fromhex(j["P"])] * 2, 160, 208); print("  drawn again, template", i, [H.pic(bytes(640 * 160) + x + bytes(L.FBN - 640 * 208)) for x in s], flush=True)
