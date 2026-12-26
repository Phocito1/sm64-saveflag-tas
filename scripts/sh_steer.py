"""S-06: steer the places of sh_scan.py. SEARCH ONLY (save states, L2). A hit counts only after sh_check.py from power-on.
    python scripts/sh_steer.py <seconds> <seed> [picture,picture ..]        -> runs/sh/hits.<seed>.jsonl, runs/sh/steer.<seed>.jsonl
One variant = another plan and other speed decays under the same camera. Three late patterns tell its RSP state; more patterns only if that state can hit with this picture."""
import collections
import glob
import json
import random
import sys
import time
import sh_lib as H
from sh_lib import L, D, CD, CL, CR
from sh_scan import picture, merged

secs, seed = float(sys.argv[1]), int(sys.argv[2])
only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
t0, rng, w, E, K = time.time(), random.Random(seed), H.World(), L.Eval(), H.pool()
E.ev.add(*L.P_first())
log, rec, POOL, n, say = open(D / f"hits.{seed}.jsonl", "a"), open(D / f"steer.{seed}.jsonl", "a"), [q for v in K.values() for q in v], collections.Counter(), 0
SRC, FB, GOOD, used = {}, {}, {}, set()


def source(p):
    if p not in SRC:
        for g in glob.glob(str(D / "pics.*.jsonl")):
            for l in open(g):
                if l.startswith('{"pic": "' + p) and l.endswith("\n"):
                    q = json.loads(l)
                    SRC.setdefault(p, []).append(q)
                    FB[p] = picture(g, q)
    return SRC.get(p)


def places():
    P, runs, got = {}, collections.Counter(), collections.defaultdict(set)
    for l in open(D / "places.jsonl"):
        if l.endswith("\n"):
            j = json.loads(l)
            P[j["picture"]] = P.get(j["picture"], 0) + j["pot"]
    for g in glob.glob(str(D / "steer.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                runs[j["pic"]] += j["sounds"]
                got[j["pic"]] |= {str(q) for q in j["hits"]}
    return P, runs, got


def pattern(tail, rich):
    t, ln = [int(v, 16) for v in tail], len(tail)
    q = ln - 16 + rng.randint(0, 5)
    while q <= ln - 7:
        t[q] |= (rng.choice((CD, CD, CL, CR)) if rich else CD) << 16
        q += rng.randint(2, 7)
    return [f"{v:08x}" for v in t]


def variant(p):
    q = rng.choice(source(p))
    pl = dict(rng.choice(POOL))
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1]]
    k = rng.randint(max(0, total - 5), min(total, 4))
    pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
    r = dict(pic=p, sounds=0, hits=[], why="missed", early=pl["early"], late=pl["late"])
    x = w.make(pl, q["r0"], 0, {int(a): b for a, b in q["cam"].items()})
    n["variants"] += 1
    if not x:
        return r
    tail, mid = x
    st, S, good, done, info = w.tail_state(tail, len(tail) - 17), [], set(), set(), dict(plan=pl, r0=q["r0"], kick=0, cam=q["cam"])
    ends, r["why"] = list(range(0x1D50A8, 0x1D5528, 8)), "state cannot hit"
    checked, i = None, 0
    while i < (240 if good else 5) and time.time() - t0 < secs + 60:
        i += 1
        t2 = tail if i == 1 else pattern(tail, rng.random() < .3)
        if str(t2) in done:
            continue
        done.add(str(t2))
        a = w.sound(st, t2)
        r["sounds"] += 1
        if not a or not a[0] or not a[1]:
            continue
        j, k = E.add(a[1])
        if j < 0:
            continue
        H.keep(E, j, k)
        S.append([a[0], k])
        if (p, k) not in GOOD:
            GOOD[p, k] = {h[2]: h[7] for h in L.cells(E, [j], [FB[p]], ends, 2)}
        if GOOD[p, k]:
            good.add(k)
            r["why"] = "can hit"
        here = L.cells(E, [j], [FB[p]], [a[0]], 1)
        E.d.fe_drop(j)
        if here:
            n["predicted"] += 1
            b = w.play(st, t2, cap=60)
            if not b or not b["changed"]:
                n["predicted, not real"] += 1
                r["why"] = "other picture" if b and b["pic"] != p else "not real"
                if b and b["pic"] != p:
                    break
                continue
            fl, s = L.stars(bytes.fromhex(b["save"]))
            key = bool(fl & 0xA0)
            n["key hits"] += key
            n["key hits, alive"] += key and bool(b["alive"])
            sec = str(b["odd"][1:3])
            r["hits"].append(sec)
            log.write(json.dumps(dict(HIT=b["wr"], pic=p, end=hex(b["end"]), st=k, flags=f"{fl:08x}", stars=s, save=b["save"], odd=b["odd"], alive=b["alive"], key=key, tag="steer", plan=info, tail=t2)) + "\n")
            log.flush()
            print("HIT", p, hex(b["end"]), f"{fl:08x}", "stars", s, b["wr"][:3], "odd", b["odd"][1:4], "alive", b["alive"], flush=True)
    if S:
        with open(D / "joint" / f"steer.{seed}.jsonl", "a") as h:
            h.write(json.dumps(dict(v=-1, s=S)) + "\n")
    n["sounds"] += r["sounds"]
    n[r["why"]] += 1
    return r


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), flush=True)
    P, runs, got = places() if (D / "places.jsonl").exists() else ({}, {}, {})
    P = {p: v for p, v in P.items() if (p in only if only else v > 2e-6) and source(p)}
    if not P:
        time.sleep(10)
        continue
    p = max(P, key=lambda p: (P[p] + (.002 if only else .0005) * len(got[p])) / (1 + runs[p] * (P[p] + .001 * len(got[p])) * .7) * rng.uniform(.5, 1.5))
    r = variant(p)
    rec.write(json.dumps(r) + "\n")
    rec.flush()
print("RESULT", seed, dict(n), flush=True)
