"""S-01: farm for save-flag hits, second version. SEARCH ONLY: plays start from save states of an input-only run (L2). A hit counts only after scripts/fast_check.py from power-on.
    python scripts/fast_farm2.py <seconds> <seed> <share of steering>       one emulator pair; new seeds only
Pictures go to runs/fast/pics.<seed>.jsonl/.bin; scripts/fast_scan.py tests them offline against the sounds that late button patterns reach and writes runs/fast/places.jsonl.
Steering: another plan, camera or set of speed decays with the same picture, three late patterns to learn its RSP state, offline test of that state at all list ends, all patterns only if it can hit."""
import collections
import glob
import json
import random
import sys
import time
import zlib
import fast_lib as L
from fast_plans import wanted, first
from pair_late import patterns, press
from n64 import CL, CR

secs, seed, share = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
D, t0, rng = L.P.ROOT / "runs/fast", time.time(), random.Random(seed)
w, E = L.World(), L.Eval()
E.ev.add(*L.P_first())
idx, binf, log = open(D / f"pics.{seed}.jsonl", "a"), open(D / f"pics.{seed}.bin", "ab"), open(D / f"farm.{seed}.jsonl", "a")
n, lap, clock = collections.Counter(), collections.Counter(), [time.time()]
KIND = collections.defaultdict(list)
for p in glob.glob(str(D / "plans.*.jsonl")):
    for l in open(p):
        for q in json.loads(l)["plans"]:
            if wanted(q, "4,2", rng):
                k = "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))
                if k in L.GOOD:
                    KIND[k].append(q)
W = {"-4_2236_-8184_2792_-2970000.0": .65, "-4_2236_8_5960_-3410000.0": .35}          # most reachable addresses per picture (runs/tmp/fast_bi.py) and best survival
seen, pos, INFO, SPLIT = set(), {}, {}, 2221
print("kinds", {k: len(v) for k, v in KIND.items()}, flush=True)


def tick(k):
    lap[k] += time.time() - clock[0]
    clock[0] = time.time()


def others():
    for p in glob.glob(str(D / "pics.*.jsonl")):
        with open(p, "rb") as h:
            h.seek(pos.get(p, 0))
            for l in h:
                if l.endswith(b"\n"):
                    pos[p] = pos.get(p, 0) + len(l)
                    q = json.loads(l)
                    seen.add(q["pic"])
                    INFO.setdefault((q["pic"], q["fam"]), []).append((p, l))


def real(a, tail, tag, info):
    """Log what a real derail did to the save block; -> True for a key hit without a spray"""
    n["derails"] += 1
    if not a["changed"]:
        return False
    fl, st = L.stars(bytes.fromhex(a["save"]))
    if sum(x[1] * (x[2] + 1) for x in a["wr"]) > 0x4000:
        n["sprays"] += 1
        return False
    key = bool(fl & L.KEYBITS)
    n["hits"] += 1
    n["key hits"] += key
    n["key hits alive"] += key and bool(a["alive"])
    log.write(json.dumps(dict(HIT=a["wr"], pic=a["pic"], end=hex(a["end"]), flags=f"{fl:08x}", stars=st, save=a["save"], odd=a["odd"], alive=a["alive"], key=key, tag=tag, plan=info, tail=tail)) + "\n")
    log.flush()
    print("HIT", a["pic"], hex(a["end"]), f"{fl:08x}", "stars", st, a["wr"][:2], "odd", a["odd"][1:3], "alive", a["alive"], tag, flush=True)
    return key


def places():
    P, runs, got, used = {}, collections.Counter(), collections.defaultdict(set), set()
    for l in open(D / "places.jsonl"):
        if l.endswith("\n"):
            j = json.loads(l)
            k = j["picture"], j["fam"]
            P[k] = P.get(k, 0) + j["pot"]
    for p in glob.glob(str(D / "steer2.*.jsonl")):
        for l in open(p):
            if l.endswith("\n"):
                j = json.loads(l)
                runs[j["pic"], j["fam"]] += 1
                used.add(((j["pic"], j["fam"]), j.get("cam"), str(j.get("early"))))
                if j["key"]:
                    got[j["pic"], j["fam"]].add(str(j["odd"]))
    return P, runs, got, used


def steer():
    """One variant of the best place."""
    others()
    P, runs, got, used = places()
    P = {q: v for q, v in P.items() if q in INFO and v > 1e-6}
    P = {q: v for q, v in P.items() if got[q] or runs[q] < min(250 * len({l for _, l in INFO[q]}), 600)}
    if not P:
        return False
    # expected value falls with failed variants (Beta-like); places that already gave hits keep a good value, with a brake
    q = max(P, key=lambda q: (P[q] * 8 + .3 * len(got[q])) / (1 + runs[q] * (.02 + P[q] * 8)) * rng.uniform(.5, 1.5))
    p, l = rng.choice(INFO[q])
    j = json.loads(l)
    with open(p.replace(".jsonl", ".bin"), "rb") as b:
        b.seek(j["off"])
        fb = zlib.decompress(b.read(j["len"]))
    pl, fam = dict(j["plan"]), j["fam"]
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    cam = json.dumps([j["r0"], j["cam"]])
    if rng.random() < .85:                                  # the picture hangs on the camera only: any plan of the same kind will do (runs/tmp/fast_bo.py)
        pl = dict(rng.choice(KIND[fam]))
        pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
        total = len(pl["early"]) + pl["late"]
    for _ in range(40):                                     # speed decays that nobody tried with this picture and camera
        k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
        if (q, cam, str(pl["early"])) not in used:
            break
    n["variants"] += 1
    x = w.make(pl, j["r0"], j["kick"], {int(k): v for k, v in j["cam"].items()})
    rec = dict(sg="".join(str(v) for _, v in sorted(pl["signs"].items())), early=pl["early"], late=pl["late"], r0=j["r0"], cam=cam, pic=q[0], fam=fam, key=0, odd=[], why="missed", runs=0)
    tick("variant")
    if x:
        tail, mid = x
        ln = len(tail)
        st, ends = w.tail_state(tail, ln - 17, w.early), sorted(L.joint()[fam][1])
        S, good, tried, same = [], {}, set(), None
        todo = patterns(ln - 16, ln - 7)
        rng.shuffle(todo)
        rec["why"] = "state cannot hit"
        for i, s in enumerate(todo):
            if i == 3 and not good:
                break
            if i > 3 and not good:
                break
            t2 = press(tail, s)
            a = w.sound(st, t2)
            rec["runs"] += 1
            if not a or not a[0] or not a[1]:
                continue
            i2, k = E.add(a[1])
            if i2 < 0:
                continue
            S.append([a[0], k])
            f = D / "jstates" / f"{k}.z"
            if not f.exists():
                f.write_bytes(E.dump(i2))
            if k not in tried:
                tried.add(k)
                for h in L.cells(E, [i2], [fb], [e for e in ends if (e > 0x1D4000) == (a[0] > 0x1D4000)], 3):
                    good[k, h[2]] = h[7]
                if good and same is None:
                    b = w.play(mid, tail, cap=30)
                    same = bool(b and b["pic"] == q[0])
                    if b:
                        real(b, tail, "base", dict(plan=pl, r0=j["r0"], kick=j["kick"], cam=j["cam"]))
                    if not same:
                        E.d.fe_drop(i2)
                        rec["why"] = "other picture"
                        break
                    n["can hit"] += 1
                    rec["why"] = "can hit"
            here = L.cells(E, [i2], [fb], [a[0]], 1)
            E.d.fe_drop(i2)
            if here:
                n["predicted"] += 1
                b = w.play(st, t2, cap=30)
                if b and real(b, t2, f"steer {s}", dict(plan=pl, r0=j["r0"], kick=j["kick"], cam=j["cam"])):
                    rec["key"] += 1
                    rec["odd"] = b["odd"][1:3]
        if S:
            with open(D / "joint" / f"{fam}.{seed}.jsonl", "a") as h:
                h.write(json.dumps(dict(v=-1, base=None, s=S, real=[])) + "\n")
        rec["st"] = sorted({k for _, k in S})
        rec["good"] = [[k, hex(e), f"{v:08x}"] for (k, e), v in good.items()][:8]
    with open(D / f"steer2.{seed}.jsonl", "a") as h:
        h.write(json.dumps(rec) + "\n")
    if rec["why"] == "can hit":
        print("  can hit", q, rec["good"], "sounds", rec["runs"], "key hits", rec["key"], flush=True)
    tick("steer")
    return True


twigs, shown, idle = 0, 0, 0
while time.time() - t0 < secs:
    if time.time() > idle and lap["steer"] + lap["variant"] < share * (time.time() - t0):
        if steer():
            continue
        idle = time.time() + 20
    if n["branches"] >= shown:
        shown = n["branches"] + 200
        print(round(time.time() - t0), dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
    if n["branches"] % 60 == 0:
        others()
    if not twigs:
        fam = rng.choices(list(KIND), [W.get(k, 0) for k in KIND])[0]
        pl, cam0, q = rng.choice(KIND[fam]), {}, rng.randint(2192, 2200)
        while q <= SPLIT:
            if rng.random() < .8:
                cam0[q] = rng.choice((CL, CR))
            q += rng.randint(2, 9)
        try:
            tr = w.trunk(pl, cam0, SPLIT)
        except RuntimeError:
            continue
        twigs = 6
    twigs -= 1
    r0, cam = rng.randint(SPLIT + 1, 2236), dict(cam0)
    q = rng.randint(SPLIT + 1, SPLIT + 6)
    while q < r0:
        cam[q] = rng.choice((CL, CR))
        q += rng.randint(2, 9)
    n["branches"] += 1
    kick = 0 if pl["xs"][1] <= -79900 else 1
    x = w.twig(tr, SPLIT, pl, r0, kick, cam)
    tick("make")
    if not x:
        n["missed"] += 1
        continue
    a = w.play(x[1], x[0], cap=2)
    tick("play")
    if a is None:
        n["no derail"] += 1
        continue
    info = dict(plan=pl, r0=r0, kick=kick, cam={str(k): v for k, v in cam.items()})
    real(a, x[0], "base", info)
    if a["pic"] == "14e764bc":
        n["black picture"] += 1
        continue
    n["old picture" if a["pic"] in seen else "pictures"] += 1
    seen.add(a["pic"])
    z = zlib.compress(a["fb"], 1)
    off = binf.tell()
    binf.write(z)
    binf.flush()
    idx.write(json.dumps(dict(pic=a["pic"], fam=fam, off=off, len=len(z), end=a["end"], **info, tail=x[0])) + "\n")
    idx.flush()
print("RESULT", seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
