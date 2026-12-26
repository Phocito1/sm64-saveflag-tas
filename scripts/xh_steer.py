"""S-08: play the places of xh_fast.py with real input and steer the sound. SEARCH ONLY (save states, L2, no RAM write). A hit counts only after xh_check.py from power-on.
    python scripts/xh_steer.py <seconds> <seed> [picture,picture .. | all]     XH_HEAD = head of the places     -> runs/xh/hits.<head>.<seed>.jsonl, st.<head>.<seed>.jsonl
One trunk = camera pattern of the place with new speeds; then many ends with other stick-back polls and late C buttons until the list end fits."""
import collections, glob, json, random, struct, sys, time
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, R
from xh_why import run
secs, seed, want = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "all"
rng, w, E, t0, n, say = random.Random(seed), H.Exit(), L.Eval(), time.time(), collections.Counter(), 0
E.ev.add(*L.P_first())
log, rec = open(D / f"hits.{H.TAG}.{seed}.jsonl", "a"), open(D / f"st.{H.TAG}.{seed}.jsonl", "a")


def places():
    P, c = {}, collections.defaultdict(collections.Counter)
    for g in glob.glob(str(D / f"fplaces.{H.TAG}.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                if want == "all" or j["pic"] in want.split(","):
                    P[j["pic"]] = j
    for g in glob.glob(str(D / f"st.{H.TAG}.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                for k in ("sounds", "hits", "bad"):
                    c[j["pic"]][k] += j[k]
    return P, c


value = H.value


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), flush=True)
    P, C = places()
    v = {p: value(P[p], C[p]) for p in P}
    if not v or max(v.values()) <= 0:
        break
    p = max(v, key=lambda p: v[p] * rng.uniform(.4, 1.6))
    j, r = P[p], dict(pic=p, sounds=0, hits=0, bad=0, ends=[])
    aim = {int(h[0], 16) for h in j["hits"]}
    UP = max(j["r0"], 2278)
    x = w.trunk(j["r0"], {int(a): b for a, b in j["cam"].items()}, rng, UP)
    n["trunks"] += 1
    if not x:
        n["no plan"] += 1
        continue
    v0, s, i, near, done = w.g.t.speed, w.g.t.save(), 0, 0, set()
    while i < 120 and (i < 8 or near >= .18 * i) and r["hits"] < 3 and r["bad"] < 3:     # only trunks whose list ends (any outcome) are often near the wanted one
        i += 1
        dec = x["dec"] if i % 3 == 0 else w.p.decs(v0, UP, x["dec"], rng, 4) or x["dec"]
        late = H.presses(rng, UP + 1, FAR, rng.randint(0, 5), (4,) if i % 4 else (4, 8, 1, 2))
        if str((dec, late)) in done:
            continue
        done.add(str((dec, late)))
        w.g.t.load(s)
        t = w.finish(dec, late, UP, j["r0"])
        if not t:
            n["missed"] += 1
            continue
        w.plain.movie(w.inputs(t) + [R] * 100)
        k, a, vi, pre, _ = run(w)
        r["sounds"] += 1
        n[k] += 1
        if pre:
            p0, z0 = struct.unpack(">2I", pre[2][48:56])
            near += min(abs((p0 & 0xFFFFFF) + z0 - e) for e in aim) <= 64
            n["same end, any kind"] += (p0 & 0xFFFFFF) + z0 in aim
        if k != "std":
            continue
        r["ends"].append(a)
        if a not in aim:
            continue
        n["right end"] += 1
        b = w.play(s[0], t, cap=60, long=30)
        if not b or not b["changed"]:
            n["right end, no write"] += 1
            r["bad"] += 1
            print("   miss", p, hex(a), "same picture", b and b["pic"] == p, b and b["wr"][:2], flush=True)
            continue
        fl, st = L.stars(bytes.fromhex(b["save"]))
        key = bool(fl & 0xA0)
        n["key hits"] += key
        n["key hits, alive"] += key and bool(b["alive"])
        r["hits"] += 1
        log.write(json.dumps(dict(HIT=b["wr"], pic=p, real=b["pic"], head=f"runs/xh/head_{H.TAG}.json", end=hex(b["end"]), flags=f"{fl:08x}", stars=st, save=b["save"], odd=b["odd"], alive=b["alive"], key=key, r0=j["r0"], cam=j["cam"], dec=dec, late=late, tail=t)) + "\n")
        log.flush()
        print("HIT", p, hex(b["end"]), f"{fl:08x}", "stars", st, b["wr"][:3], "odd", b["odd"][1:4], "alive", b["alive"], flush=True)
    rec.write(json.dumps(r) + "\n")
    rec.flush()
    n["sounds"] += r["sounds"]
print("RESULT", H.TAG, seed, dict(n), flush=True)
