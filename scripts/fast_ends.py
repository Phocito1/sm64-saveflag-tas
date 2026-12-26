"""S-01: push one place that can be reached. SEARCH ONLY (L2).
    python scripts/fast_push.py <seconds> <seed> <picture>
Two arms in turn: more and richer late patterns (C-down, C-left, C-right, longer window) on variants whose state can hit, and new speed decays for more such variants."""
import collections
import glob
import json
import random
import sys
import time
import zlib
import fast_lib as L
from pair_late import press
from n64 import CD, CL, CR

secs, seed, pic = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
D, t0, rng = L.P.ROOT / "runs/fast", time.time(), random.Random(seed)
w, E, n = L.World(), L.Eval(), collections.Counter()
E.ev.add(*L.P_first())
log = open(D / f"tmp.{seed}.jsonl", "a")
SRC = [(g, json.loads(l)) for g in glob.glob(str(D / "pics.*.jsonl")) for l in open(g) if l.startswith('{"pic": "' + pic)]
g, j = SRC[0]
fam = j["fam"]
with open(g.replace(".jsonl", ".bin"), "rb") as b:
    b.seek(j["off"])
    fb = zlib.decompress(b.read(j["len"]))
ends = sorted(L.joint()[fam][1])
ends = sorted(set(ends) | {e for e in range(0x1D1D80, 0x1D2320, 8)})
PLANS = []
from fast_plans import first
for p in glob.glob(str(D / "plans.*.jsonl")):
    for l in open(p):
        for q in json.loads(l)["plans"]:
            if "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)))) == fam:
                PLANS.append(q)
GOOD, used, seen = {}, set(), {}                                   # (source, early) -> [tail, state near the end, good list ends per state, tries]


def key(snap):
    i, k = E.add(snap)
    if i < 0:
        return None, None
    if k not in seen:
        seen[k] = {h[2]: h[7] for h in L.cells(E, [i], [fb], [e for e in ends if (e > 0x1D4000) == (E.ev.info(i)[0] > 0x1D4000)], 4)}
        if seen[k]:
            print("  state", k[:4], "hits at", {hex(e): f"{v:08x}" for e, v in seen[k].items()}, flush=True)
    h = L.cells(E, [i], [fb], [E.ev.info(i)[0]], 1)
    E.d.fe_drop(i)
    return k, h


def played(x, t2, st, info, tag):
    b = w.play(st, t2, cap=60)
    if not b or not b["changed"]:
        n["predicted, not real"] += 1
        return
    fl, s = L.stars(bytes.fromhex(b["save"]))
    k = bool(fl & L.KEYBITS)
    n["KEY HIT"] += k
    log.write(json.dumps(dict(HIT=b["wr"], pic=b["pic"], end=hex(b["end"]), flags=f"{fl:08x}", stars=s, save=b["save"], odd=b["odd"], alive=b["alive"], key=k, tag=tag, plan=info, tail=t2)) + "\n")
    log.flush()
    print("HIT", b["pic"], hex(b["end"]), f"{fl:08x}", "stars", s, b["wr"][:2], "odd", b["odd"][1:4], "alive", b["alive"], tag, flush=True)


def new():
    """One new variant; three sounds."""
    s = rng.randrange(len(SRC))
    j = SRC[s][1]
    pl = dict(rng.choice(PLANS) if n["variants"] >= len(KNOWN) else j["plan"])          # the picture hangs on the camera only (runs/tmp/fast_bo.py)
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    if n["variants"] < len(KNOWN):
        s, pl["early"], pl["late"] = KNOWN[n["variants"]]
        j = SRC[s][1]
    elif rng.random() < .5 or not GOOD:
        e = pl["early"]
    else:
        if GOOD and rng.random() < .7:
            pl = dict(rng.choice(list(GOOD.values()))[4]["plan"])
            total = len(pl["early"]) + pl["late"]
        for _ in range(60):
            if GOOD and rng.random() < .5:                          # change one decay of a variant that can hit
                e = list(rng.choice(list(GOOD.values()))[4]["plan"]["early"])
                if e:
                    e[rng.randrange(len(e))] = rng.choice(free)
                e = sorted(set(e))
            else:
                e = sorted(rng.sample(free, rng.randint(max(0, total - 7), min(total, 4, len(free)))))
            if (s, str(e)) not in used and 0 <= total - len(e) <= 7:
                break
    if n["variants"] >= len(KNOWN):
        pl["early"], pl["late"] = e, total - len(e)
    used.add((s, str(pl["early"])))
    name = n["variants"]
    n["variants"] += 1
    x = w.make(pl, j["r0"], j["kick"], {int(k): v for k, v in j["cam"].items()})
    if not x:
        n["missed"] += 1
        return
    tail, mid = x
    st, info = w.tail_state(tail, len(tail) - 17), dict(plan=pl, r0=j["r0"], kick=j["kick"], cam=j["cam"])
    ks = set()
    for i in range(4):
        t2 = pattern(tail, i % 2)
        a = w.sound(st, t2)
        if a and a[0] and a[1]:
            k, h = key(a[1])
            ks.add(k)
            if h:
                played(x, t2, st, info, "new")
    if any(seen.get(k) for k in ks):
        b = w.play(mid, tail, cap=2)
        n["can hit"] += 1
        if b and b["pic"] == pic:
            n["can hit, same picture"] += 1
            GOOD[s, name] = [x, st, collections.Counter(), 0, info]
            print("  variant", pl["early"], pl["late"], "can hit", {k[:4]: [hex(e) for e in seen[k]] for k in ks if seen.get(k)}, flush=True)


def pattern(tail, rich):
    t, ln = [int(v, 16) for v in tail], len(tail)
    q = ln - 16 + rng.randint(0, 4)
    while q <= ln - 7:
        t[q] |= (rng.choice((CD, CD, CL, CR)) if rich else CD) << 16
        q += rng.randint(1, 7)
    return [f"{v:08x}" for v in t]


KNOWN = []
for p in glob.glob(str(D / "steer2.*.jsonl")):
    for l in open(p):
        r = json.loads(l) if l.endswith("\n") else {}
        if r.get("pic") == pic and r["why"] == "can hit":
            for s, (_, q) in enumerate(SRC):
                if json.dumps([q["r0"], q["cam"]]) == r["cam"]:
                    KNOWN.append((s, r["early"], r["late"]))
        elif r.get("pic") == pic and "early" in r:
            used.add((0, str(r["early"])))
print("sources", len(SRC), "known variants", KNOWN, flush=True)
while not GOOD:
    new()
(kk, (x, st, cnt, tries, info)), = list(GOOD.items())[:1]
json.dump(dict(info, tail=x[0]), open(D / f"variant.{pic}.{seed}.json", "w"))
tail = x[0]; ln = len(tail); print("tail", ln, "last entries", tail[-20:])
st = w.tail_state(tail, ln - 36)
def go(ps):
    t = [int(v, 16) for v in tail]
    for q, b in ps: t[ln - q] |= b << 16
    a = w.sound(st, [f"{v:08x}" for v in t])
    if not a or not a[0]: return None
    i, k = E.add(a[1]); r = (hex(a[0])[4:], str(k)[:4]) ; 
    if i >= 0: E.d.fe_drop(i)
    return r
print("none", go([]))
for b, nm in ((CD, "CD"), (CL, "CL"), (CR, "CR")):
    print(nm, [(q, go([(q, b)])) for q in range(34, 5, -1)], flush=True)
S = collections.Counter()
for z in range(60):
    ps = [(q, CD) for q in sorted(rng.sample(range(8, 34), rng.randint(2, 4)), reverse=True)]
    r = go(ps); print([q for q, _ in ps], r)