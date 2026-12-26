"""S-11 diagnosis: does the real play of a drawn place reach the same camera place and picture?  python scripts/ss_diag.py <picture>"""
import sys, json, glob, struct, collections, random
import sh_lib as H
from n64 import sym; H.sym = sym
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
def state(tail):
    w.plain.load(w.tail_state(tail, len(tail) - 12)); m = w.plain
    return f3(m.read(LK, 12)), f3(m.read(LK + 0x0C, 12)), f3(m.read(H.sym("gMarioStates") + 0x3C, 12)), hex(m.u16(H.sym("gMarioStates") + 0x2E))
K = [q for v in H.pool().values() for q in v]; print("plans", len(K), collections.Counter((q["yaw2"], round(q["v"])) for q in K).most_common(12), flush=True)
for s in (1222, 1223):
    T = templates(s)
    for i, t in enumerate(T): print("seed", s, "tpl", i, t["pic"], t["plan"]["yaw2"], t["plan"]["v"], "r0", t.get("r0", t["plan"].get("r0")), {k: v for k, v in t.items() if k not in ("tail", "plan", "save")}, "\n    ", state(t["tail"]), flush=True)
    rows = [json.loads(l) for l in open(O / f"strips.{s}.jsonl")][:4000]
    for q in random.Random(2).sample(rows, 10):
        pl = dict(T[q[6]]["plan"]); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
        x = w.make(pl, q[1], 0, {int(a): b for a, b in q[2].items()})
        if not x: print("make failed"); continue
        a = w.play(w.plain.save(), x[0], cap=1); print("tpl", q[6], q[0], a and a["pic"], a and a["pic"] == q[0], f3(bytes.fromhex(q[3])), state(x[0]), flush=True)
