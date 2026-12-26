"""S-06: play the camera places of sh_fast.py with real input and steer the sound. SEARCH ONLY (save states, L2, no RAM write). A hit counts only after sh_check.py from power-on.
    python scripts/sh_steer2.py <seconds> <seed> [all | picture,picture ..]     default: only FAST places (door open, moat drained, under 50 stars)
    -> runs/sh/hits.<seed>.jsonl, runs/sh/st2.<seed>.jsonl
One variant = random plan and speed decays under the camera pattern of the place. Its real picture is tested again offline; late C patterns then look for the right list end and RSP state."""
import collections
import glob
import json
import random
import sys
import time
import sh_lib as H
from sh_lib import L, D, CD, CL, CR

secs, seed, want = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "fast"
t0, rng, w, E = time.time(), random.Random(seed), H.World("none"), L.Eval()
E.ev.add(*L.P_first())
POOL, n, say = [q for v in H.pool().values() for q in v], collections.Counter(), 0
log, rec = open(D / f"hits.{seed}.jsonl", "a"), open(D / f"st2.{seed}.jsonl", "a")
ALL = list(range(0x1D50A8, 0x1D5528, 8))
DOM = {p.stem[:5]: p for p in (D / "jstates").glob("*.z")}                       # first 5 letters -> file; loaded when a place needs it
GOOD, FBS, LOADED = {}, {}, {}
ROWS = [json.loads(l) for l in open(D / "pics.31.jsonl")]


def template(j):
    """The plan whose far moves sh_fast.py <seed s> used for drawing. Another speed gives a slightly different picture."""
    pl = dict(j.get("tplan") or next(q for q in ROWS[j["seed"] % 20:] if q["pic"] != "3596a469")["plan"])
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    return pl


def places():
    P, runs, got = {}, collections.defaultdict(collections.Counter), collections.defaultdict(set)
    for g in glob.glob(str(D / "fplaces.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = dict(json.loads(l), seed=int(g.split(".")[-2]))
                if want == "all" or want == "fast" and j["fast"] or j["pic"] in want.split(","):
                    P[j["pic"]] = j
    for g in glob.glob(str(D / "st2.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                c = runs[j["pic"]]
                c["variants"] += 1
                c["sounds"] += j["sounds"]
                c[j["why"]] += 1
                got[j["pic"]] |= set(map(str, j["hits"]))
    return P, runs, got


def value(p, P, runs, got):
    c = runs[p]
    if c["picture cannot hit"] >= 8 and not c["can hit"]:
        return 0
    return (20 if P[p]["fast"] else 1) * (P[p]["pot"] + .004 * min(len(got[p]), 3)) / (1 + c["sounds"] * P[p]["pot"] + c["sounds"] / 1500 + 2 * max(0, len(got[p]) - 6))


def pattern(tail, rich):
    t, ln = [int(v, 16) for v in tail], len(tail)
    q = ln - 16 + rng.randint(0, 6)
    while q <= ln - 7:
        t[q] |= (rng.choice((CD, CD, CL, CR)) if rich else CD) << 16
        q += rng.randint(2, 8)
    return [f"{v:08x}" for v in t]


def variant(j):
    p, pl = j["pic"], template(j) if rng.random() < .95 else dict(rng.choice(POOL))
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    k = rng.randint(max(0, total - 5), min(total, 4))
    if rng.random() < .7:
        pl["early"], pl["late"] = sorted(rng.sample([x + 1 for x in js[:-1]], k)), total - k
    if any(h[1] == "47f6a" for h in j["hits"]) and rng.random() < .5:    # the only calibration variant with a good share (6 of 20) of this state had these sounds
        pl["early"], pl["late"] = [rng.choice((2190, 2192, 2194, 2196, 2198)), 2218, 2220], 1
    r = dict(pic=p, sounds=0, hits=[], why="missed", early=pl["early"], late=pl["late"], v=pl["v"], real=None)
    n["variants"] += 1
    x = w.make(pl, j["r0"], 0, {int(a): b for a, b in j["cam"].items()})
    if not x:
        return r
    tail, info = x[0], dict(plan=pl, r0=j["r0"], kick=0, cam=j["cam"])
    a = w.play(w.plain.save(), tail, cap=1)
    if not a:
        r["why"] = "no derail"
        return r
    r["real"] = a["pic"]
    fb = a["fb"]
    if a["pic"] not in FBS:
        for h in j["hits"]:
            if h[1] not in LOADED:
                LOADED[h[1]] = E.load(DOM[h[1]].read_bytes())
        FBS[a["pic"]] = bool(L.cells(E, [LOADED[h[1]] for h in j["hits"]], [fb], ALL, 2))
    r["same picture"] = a["pic"] == p
    if not FBS[a["pic"]]:
        r["why"] = "picture cannot hit"
        return r
    st, S, good, done, i = w.tail_state(tail, len(tail) - 17), [], set(), set(), 0
    r["why"] = "state cannot hit"
    while i < (250 if good else 7) and len(r["hits"]) < 6 and time.time() - t0 < secs + 60:
        i += 1
        t2 = tail if i == 1 else pattern(tail, rng.random() < .3)
        if str(t2) in done:
            continue
        done.add(str(t2))
        a = w.sound(st, t2)
        r["sounds"] += 1
        if not a or not a[0] or not a[1]:
            continue
        h, k = E.add(a[1])
        if h < 0:
            continue
        H.keep(E, h, k)
        S.append([a[0], k])
        q = r["real"], k
        if q not in GOOD:
            GOOD[q] = {c[2] for c in L.cells(E, [h], [fb], ALL, 2)}
        if GOOD[q]:
            good.add(k)
            r["why"] = "can hit"
        E.d.fe_drop(h)
        if a[0] not in GOOD[q]:
            continue
        n["predicted"] += 1
        b = w.play(st, t2, cap=60, long=30)
        if not b or not b["changed"]:
            n["predicted, not real"] += 1
            continue
        fl, s = L.stars(bytes.fromhex(b["save"]))
        key, sec = bool(fl & 0xA0), str(b["odd"][1:3])
        n["key hits"] += key
        n["key hits, alive"] += key and bool(b["alive"])
        r["hits"].append(sec)
        log.write(json.dumps(dict(HIT=b["wr"], pic=p, real=r["real"], end=hex(b["end"]), st=k, flags=f"{fl:08x}", stars=s, save=b["save"], odd=b["odd"], alive=b["alive"], key=key, tag="steer2", plan=info, tail=t2)) + "\n")
        log.flush()
        print("HIT", p, hex(b["end"]), f"{fl:08x}", "stars", s, b["wr"][:3], "odd", b["odd"][1:4], "alive", b["alive"], flush=True)
    if S:
        with open(D / "joint" / f"st2.{seed}.jsonl", "a") as h:
            h.write(json.dumps(dict(v=-1, s=S)) + "\n")
    n["sounds"] += r["sounds"]
    n[r["why"]] += 1
    return r


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), flush=True)
    P, runs, got = places()
    v = {p: value(p, P, runs, got) for p in P}
    if not v or max(v.values()) <= 0:
        time.sleep(5)
        continue
    p = max(v, key=lambda p: v[p] * rng.uniform(.5, 1.5))
    r = variant(P[p])
    if r["why"] not in ("state cannot hit", "missed"):
        print("  ", p, P[p]["hits"][0], r["why"], "same picture", r.get("same picture"), "sounds", r["sounds"], "hits", len(r["hits"]), flush=True)
    rec.write(json.dumps(r) + "\n")
    rec.flush()
print("RESULT", seed, dict(n), flush=True)
