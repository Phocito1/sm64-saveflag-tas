"""S-12, offline: stored pictures of S-01 x all RSP states and list ends seen in one setting behind the new head (runs/rf/joint).  python scripts/rf_scan2.py <setting> <seconds> <threads>  -> runs/rf/scan2.<setting>.jsonl"""
import collections, glob, json, os, sys, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
from rf_render import KINDS
D, setting, secs, th, t0 = L.P.ROOT / "runs/rf", sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), time.time()
E = L.Eval(); E.ev.add(*L.P_first())
S, X, allX, ids, had = {k: collections.Counter() for k in KINDS}, {k: collections.Counter() for k in KINDS}, collections.Counter(), {}, {}
for k in KINDS:
    for g in glob.glob(str(D / f"joint/2.6.{setting}.{k}.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                s = json.loads(l)["s"]
                for e, q, _ in s:
                    if e < 0x1D4000: S[k][q] += 1 / len(s); X[k][e] += 1 / len(s)
    a, b = sum(S[k].values()), sum(X[k].values())
    S[k] = {q: v / a for q, v in S[k].items()}; X[k] = {q: v / b for q, v in X[k].items()}
    for q in S[k]: ids[q] = E.load((D / "jstates" / f"{q}.z").read_bytes())
    print(k, "states", len(S[k]), "ends", len(X[k]), flush=True)
name = {i: q for q, i in ids.items()}
out, n, say = open(D / f"scan2.{setting}.jsonl", "w"), collections.Counter(), time.time()
def run(k, B):
    lo, hi = min(X[k]), max(X[k]); by = collections.defaultdict(list); en = list(range(lo, hi + 1, 8))
    for h in L.cells(E, [ids[q] for q in S[k]], [f for _, f in B], en, th): by[h[1]].append(h)
    n["cells"] += len(S[k]) * len(B) * len(en); n["pictures"] += len(B)
    sm = lambda e: (X[k].get(e, 0) * 2 + X[k].get(e - 8, 0) + X[k].get(e + 8, 0)) / 4
    for j, hs in by.items():
        r = [[hex(h[2]), name[h[0]], f"{h[7]:08x}", L.stars(h[5:])[1], h[4], round(S[k][name[h[0]]], 4), round(sm(h[2]), 5)] for h in hs]
        f = [x for x in r if int(x[2], 16) & 0xA0 and int(x[2], 16) & 0x200 and x[3] < 50]
        d = dict(pic=B[j][0], fam=k, pot=sum(x[5] * x[6] for x in r), fast_pot=sum(x[5] * x[6] for x in f), fast=len(f), hits=f + [x for x in r if x not in f][:8])
        n["key places"] += 1; n["fast places"] += bool(f); out.write(json.dumps(d) + "\n"); out.flush()
        if f: print("FAST", B[j][0], k, "pot %.1e" % d["fast_pot"], f[:4], flush=True)
        else: print("key", B[j][0], k, "pot %.1e" % d["pot"], r[0], len(r), flush=True)
buf, seen = {k: [] for k in KINDS}, set()
for g in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    with open(g.replace(".jsonl", ".bin"), "rb") as b:
        for l in open(g):
            q = json.loads(l)
            if q["fam"] in buf and S[q["fam"]] and q["pic"] not in seen:
                seen.add(q["pic"]); b.seek(q["off"]); B = buf[q["fam"]]; B.append((q["pic"], zlib.decompress(b.read(q["len"]))))
                if len(B) == 64: run(q["fam"], B); B.clear()
            if time.time() - say > 60: say = time.time(); print(round(say - t0), dict(n), flush=True)
            if time.time() - t0 > secs: break
for k in KINDS:
    if buf[k]: run(k, buf[k])
print("RESULT", dict(n), round(time.time() - t0), "s", flush=True)
