"""S-01: farm for save-flag hits. SEARCH ONLY: plays start from save states of an input-only run (L2). A hit counts only after scripts/fast_check.py from power-on.
    python scripts/fast_farm.py <seconds> <seed> [plan filter]          one emulator; appends runs/fast/farm.<seed>.jsonl. Use new seeds, never repeat one.
Per camera prefix many branches (turns), per branch one real derail -> picture + its own RSP state. Offline (fast_eval.dll): this picture at all list ends of its window with
its own state, the states seen on the same kind of plan, and the most common ones. Hit = byte 0x20770B gets a key 2 or upstairs bit and at most 64 blocks are written.
Then late button patterns are played on this input to reach that sound."""
import collections
import glob
import json
import random
import sys
import time
import fast_lib as L
from fast_plans import wanted, first
from pair_late import patterns, press
from n64 import CL, CR
from pair_model import start
import pickle

secs, seed = float(sys.argv[1]), int(sys.argv[2])
filt = sys.argv[3] if len(sys.argv) > 3 else "all"
D = L.P.ROOT / "runs/fast"
f, t0, n, lap, clock = open(D / f"farm.{seed}.jsonl", "a"), time.time(), collections.Counter(), collections.Counter(), [time.time()]
w, E = L.World(), L.Eval()
rng = random.Random(seed)
FIRST = []
for q in json.load(open(L.P.ROOT / "runs/pair/states.json"))[:int(6)]:
    ram, d, im, _ = start(pickle.load(open(L.P.ROOT / q["path"], "rb")))
    i = E.ev.add(ram, d, im)
    FIRST.append((i, E.key(i)))
STATES, seen, pairs, out = {k: [i, 0] for i, k in FIRST}, set(), set(), set()
BYPLAN, CLS = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)


def note(**k):
    f.write(json.dumps(k) + "\n")
    f.flush()


def tick(k):
    lap[k] += time.time() - clock[0]
    clock[0] = time.time()


def others():
    """Pictures that any worker of this farm has tested."""
    for p in glob.glob(str(D / "farm.*.jsonl")):
        with open(p) as h:
            h.seek(pos.get(p, 0))
            for l in h:
                if l.startswith('{"pic"') and l.endswith("\n"):
                    seen.add(l[9:17])
                    pos[p] = pos.get(p, 0) + len(l) + (sys.platform == "win32")


pos = {}


LIB = D / "states"


def library():
    """States that any worker recorded for the families in use (new files only)."""
    for d in LIB.glob("*"):
        fam = KEYS.get(d.name)
        if fam is None:
            continue
        for q in d.glob("*.z"):
            if q.name in loaded or len(BYPLAN[fam]) >= 400:
                continue
            loaded.add(q.name)
            k = q.stem.split("_")[1]
            if k in STATES:
                BYPLAN[fam][k] += 1
                continue
            try:
                STATES[k] = [E.load(q.read_bytes()), 1]
            except Exception:
                continue
            BYPLAN[fam][k] += 1


loaded = set()


def own(snap, fam, fb=None):
    """RSP state of a real derail; kept if new. -> (key, offline result with picture fb at this very list end)"""
    i, k = E.add(snap)
    if i < 0:
        return None, None
    h = E.one(i, fb) if fb else None
    if k in STATES:
        E.d.fe_drop(i)
    else:
        STATES[k] = [i, 0]
        d = LIB / ("_".join(map(str, fam)))
        d.mkdir(parents=True, exist_ok=True)
        if len(BYPLAN[fam]) < 400:
            (d / f"{seed}_{k}.z").write_bytes(E.dump(i))
    STATES[k][1] += 1
    BYPLAN[fam][k] += 1
    return k, h


def real(a, tail, tag, plan):
    """Log what the real derail did; -> True for an aimed key hit"""
    n["derails"] += 1
    n["alive"] += bool(a["alive"])
    out.add((a["end"], str(a["wr"][:4]), str(a["odd"][1:3])))
    if not a["changed"]:
        return False
    fl, st = L.stars(bytes.fromhex(a["save"]))
    size = sum(x[1] * (x[2] + 1) for x in a["wr"])
    n["save block changed"] += 1
    if size > 0x4000:
        n["sprays"] += 1
        return False
    key = bool(fl & L.KEYBITS)
    n["AIMED"] += 1
    n["AIMED KEY"] += key
    note(HIT=a["wr"], pic=a["pic"], end=hex(a["end"]), flags=f"{fl:08x}", stars=st, save=a["save"], odd=a["odd"], alive=a["alive"], key=key, tag=tag, plan=plan, tail=tail)
    print("HIT", a["pic"], hex(a["end"]), f"{fl:08x}", "stars", st, a["wr"][:3], "odd", a["odd"][1:3], "alive", a["alive"], tag, flush=True)
    return key


def steer(tail, pic, fb, plan, fam, budget=143, lo=16):
    """Late C-down patterns on one input. The sound of each is recorded without pictures and tested offline with the known picture; predicted hits are played for real."""
    ln = len(tail)
    st = w.tail_state(tail, ln - lo - 1)
    P = patterns(ln - lo, ln - 7)
    if len(P) > budget:
        P = rng.sample(P, budget)
    ends, hit, pred, sts = collections.Counter(), 0, 0, collections.Counter()
    for s in P:
        n["steer"] += 1
        t2 = press(tail, s)
        a = w.sound(st, t2)
        if not a:
            continue
        ends[a[0]] += 1
        k, h = own(a[1], fam, fb)
        sts[k] += 1
        if h and h[3] != 6 and h[4] <= 64 and h[7] & L.KEYBITS:
            pred += 1
            n["predicted"] += 1
            b = w.play(st, t2)
            n["predicted and real"] += bool(b and b["changed"] and b["pic"] == pic)
            hit += bool(b and real(b, t2, f"steer {s}", plan))
    note(steered=pic, ways=0, runs=len(P), predicted=pred, hits=hit, ends={hex(k): v for k, v in sorted(ends.items())}, states=dict(sts))
    print("  steered", pic, "runs", len(P), "ends", len(ends), "states", len(sts), "predicted", pred, "key hits", hit, flush=True)
    tick("steer")
    return hit


POOL = [q for p in glob.glob(str(D / "plans.*.jsonl")) for q in map(json.loads, open(p)) for q in q["plans"] if wanted(q, filt, rng)]
KIND = collections.defaultdict(list)
for q in POOL:
    KIND[first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)].append(q)
KEYS = {"_".join(map(str, k)): k for k in KIND}
BAD = collections.defaultdict(lambda: [0, 0])
print("plans", len(POOL), "kinds", len(KIND), flush=True)
shown = twigs = 0
SPLIT, SURV = 2221, collections.defaultdict(lambda: [0, 0])


def places():
    """All places found so far (this farm and scripts/pair_farm.py), good second-task classes only, with the number of sounds already tried on them."""
    P, runs, got, ways = {}, collections.Counter(), collections.defaultdict(set), collections.defaultdict(list)
    for q in glob.glob(str(D / "farm.*.jsonl")) + glob.glob(str(D / "steer.*.jsonl")) + glob.glob(str(L.P.ROOT / "runs/pair/farm.*.jsonl")):
        for l in open(q):
            if not l.endswith("\n"):
                continue
            if l.startswith('{"pic"') and '"plan"' in l:
                ways[l[9:17]].append(l)
            elif '"PLACE"' in l:
                j = json.loads(l)
                if "xs" in j["plan"] and wanted(j["plan"], filt, rng):
                    k = j.get("picture") or j["pic"]
                    if k not in P or P[k].get("pot", 0) < j.get("pot", 0):
                        P[k] = j
            elif l.startswith('{"steered"') and '"runs"' in l:
                j = json.loads(l)
                runs[j["steered"]] += j["runs"]
            elif l.startswith('{"HIT"') and '"key": true' in l:
                j = json.loads(l)
                got[j["pic"]].add((j["flags"], str(j["odd"][1:3])))
    return P, runs, got, ways


SHARE = float(sys.argv[4]) if len(sys.argv) > 4 else .4
PE = {int(k, 16): v for k, v in {"-0x100": 6, "-0xc0": 6, "-0x80": 53, "-0x40": 146, "0x0": 150, "0x40": 238, "0x80": 126, "0xc0": 148, "0x100": 124, "0x140": 53, "0x180": 169, "0x1c0": 190,
      "0x200": 25, "0x240": 61, "0x280": 40, "0x2c0": 16}.items()}                 # list end minus base list end in earlier steering, by 0x40 (runs/tmp/fast_r.py)


def pend(d):
    return PE.get(d >> 6 << 6, 1) / sum(PE.values()) / 8


def score(q, runs, got):
    """Expected key hits per steering run, less after runs without one."""
    p = q.get("pot", 1e-6)
    return (p + got * .004) / (1 + runs * (.0015 + got * .001))


FORCE = sys.argv[5] if len(sys.argv) > 5 else None          # only steer this picture, starting from every plan and camera of runs/pair/farm.*.jsonl that gave it


def forced():
    v = [l for g in glob.glob(str(L.P.ROOT / "runs/pair/farm.*.jsonl")) + glob.glob(str(D / "farm.*.jsonl")) for l in open(g) if '"PLACE"' in l and FORCE in l]
    return {FORCE: dict(json.loads(v[0]), pot=1)}, collections.Counter(), collections.defaultdict(set), {FORCE: v}


def steer_step():
    n["steer steps"] += 1
    P, runs, got, ways = forced() if FORCE else places()
    q = max(P, key=lambda q: score(P[q], runs[q], len(got[q])) * rng.uniform(.6, 1.4)) if P else None
    if not q or score(P[q], runs[q], len(got[q])) < 1e-5:
        return
    j = P[q]
    if ways[q] and rng.random() < .75:                      # another plan and camera that gave the same picture: other sounds
        j = json.loads(rng.choice(ways[q]))
    pl = dict(j["plan"])
    pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    fam = (first(pl)[1], pl["p"], pl["yaw1"], pl["yaw2"], round(pl["v"], -4))
    total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
    free = [x + 1 for x in js[:-1] if x + 1 != 2222]
    if rng.random() < .6:
        k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
    n["variants"] += 1
    x = w.make(pl, j["r0"], j["kick"], {int(k): v for k, v in j["cam"].items()})
    a = x and w.play(x[1], x[0], snap=True, cap=30)
    tick("variant")
    if n["variants"] % 10 == 0:
        print(round(time.time() - t0), dict(n), "outcomes", len(out), "states", len(STATES), {k: round(v) for k, v in lap.items()}, flush=True)
    if not a or a["pic"] != q:
        n["variant fails"] += 1
        return
    n["same picture"] += 1
    info = dict(plan=pl, r0=j["r0"], kick=j["kick"], cam=j["cam"])
    own(a["snap"], fam)
    real(a, x[0], "base", info)
    if steer(x[0], q, a["fb"], info, fam, 120 if runs[q] < 400 else 60, 16):
        steer(x[0], q, a["fb"], info, fam, 60, 16)


while FORCE and time.time() - t0 < secs:
    steer_step()
while time.time() - t0 < secs:
    if lap["steer"] + lap["variant"] < SHARE * (time.time() - t0) and time.time() - t0 > 60 and lap["steer"] >= 0:
        before = n["steer"]
        steer_step()
        if n["steer"] == before:
            lap["variant"] += 15
    if n["branches"] % 40 == 0:
        others()
        library()
    if n["branches"] >= shown:
        shown = n["branches"] + 200
        print(round(time.time() - t0), dict(n), "outcomes", len(out), "states", len(STATES), {k: round(v) for k, v in lap.items()}, {k: dict(v) for k, v in CLS.items()}, flush=True)
    if not twigs:
        fam = rng.choice([k for k in KIND if (BAD[k][1] or BAD[k][0] < 2) and (SURV[k][1] < 40 or SURV[k][0] > .1 * SURV[k][1])])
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
        tick("trunk")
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
    BAD[fam][bool(x)] += 1
    if not x:
        n["missed"] += 1
        continue
    tail, mid = x
    a = w.play(mid, tail, snap=True, cap=30 if SURV[fam][1] < 60 else 2)
    tick("play")
    if a is None:
        n["no derail"] += 1
        continue
    if SURV[fam][1] >= 60:
        a["alive"] = None                                   # not watched
    info = dict(plan=pl, r0=r0, kick=kick, cam={str(k): v for k, v in cam.items()})
    k0, _ = own(a["snap"], fam)
    real(a, tail, "base", info)
    if SURV[fam][1] < 60:
        SURV[fam][0] += a["alive"]
        SURV[fam][1] += 1
    CLS[fam[0]]["alive"] += bool(a["alive"])
    CLS[fam[0]]["derails"] += a["alive"] is not None
    Eb, old = a["end"], a["pic"] in seen
    if a["pic"] == "14e764bc":
        n["black picture"] += 1
        continue
    note(pic=a["pic"], end=hex(Eb), alive=a["alive"], old=old, x=pl["xs"][:3], fam=str(fam), odd=a["odd"][1:3], st=k0, **info)
    if not 0x1D1000 < Eb < 0x1D8000:
        continue
    n["old picture" if old else "pictures"] += 1
    seen.add(a["pic"])
    ks = [k0] if k0 else []
    if old and (not ks or (a["pic"], k0) in pairs):
        continue
    pairs.add((a["pic"], k0))
    for k, _ in BYPLAN[fam].most_common(0 if old else 160):
        if k not in ks:
            ks.append(k)
    for _, k in FIRST:
        if k not in ks and len(ks) < 12 and not old:
            ks.append(k)
    ids = [STATES[k][0] for k in ks]
    hits, t = E.scan(ids, [a["fb"]], max(0x1D1D80, Eb - 0x240), Eb + 0x2C0)
    n["evals"] += t[0]
    n["changed offline"] += t[2]
    tick("offline")
    if not hits:
        continue
    name = dict(zip(ids, ks))
    weight = max(sum(BYPLAN[fam][name[h[0]]] for h in hits if h[2] == e) for e in {h[2] for h in hits}) / max(1, sum(BYPLAN[fam][k] for k in ks))
    tot = max(1, sum(BYPLAN[fam][k] for k in ks))
    pot = sum((.7 * BYPLAN[fam][name[h[0]]] / tot + .3 * (name[h[0]] == k0)) * pend(h[2] - Eb) for h in hits)
    n["places"] += 1
    note(PLACE=[[hex(h[2]), name[h[0]], f"{h[7]:08x}", h[4]] for h in hits], picture=a["pic"], base=hex(Eb), weight=round(weight, 3), pot=pot, alive=a["alive"], odd=a["odd"], fam=str(fam), **info, tail=tail)
    print("PLACE", a["pic"], "base", hex(Eb), len(hits), [(hex(h[2]), name[h[0]][:4], f"{h[7]:08x}", "blocks", h[4]) for h in hits][:5], "weight", round(weight, 3), "hits per run", f"{pot:.1e}", "base alive", a["alive"], fam, flush=True)
note(total=dict(n), outcomes=len(out), seconds=secs, seed=seed)
print("RESULT", seed, dict(n), "outcomes", len(out), "states", len(STATES), {k: round(v) for k, v in lap.items()}, {k: dict(v) for k, v in CLS.items()}, flush=True)
