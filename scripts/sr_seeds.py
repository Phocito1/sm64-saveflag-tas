"""S-19 step 2, offline (L2 model, no emulator): stored real pictures of the cs / rf / S-01 family (Mario's movement kind -4_2236_8_5960) against RSP states and list ends seen in cm.
    python scripts/sr_seeds.py <seconds> <threads> <states> <limit>     -> runs/sr/seeds.jsonl"""
import random, time
from sr_lib import *
secs, th, ns, lim = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); E = evaluator(); PR, S, X, SX, N = pairs(E, ns, lim)
W = {(k, e): w for _, k, en in PR for e, w in en.items()}; print("states", len(PR), "pairs", len(W), "weight covered", round(sum(W.values()), 3), flush=True)
FAM = "-4_2236_8_5960_-3410000.0"; seen, jobs = set(), []
for g in glob.glob("runs/rf/cams.*.jsonl") + glob.glob("runs/rf/multi.*.jsonl") + glob.glob("runs/cs/cams.*.jsonl") + glob.glob("runs/rf/fplaces.*.jsonl"):
    for l in open(g):
        if not l.endswith("\n"): continue
        q = json.loads(l)
        if q.get("fam") == FAM and q["pic"] not in seen: seen.add(q["pic"]); jobs.append((q["pic"], q["r0"], q["cam"], lambda q=q: zlib.decompress(bytes.fromhex(q["fb"]))))
a = len(jobs)
for g in glob.glob("runs/fast/pics.*.jsonl"):
    for l in open(g):
        if FAM in l and l.endswith("\n"):
            q = json.loads(l)
            if q["pic"] not in seen: seen.add(q["pic"]); jobs.append((q["pic"], q["r0"], q["cam"], lambda g=g, q=q: rd(g, q)))


def rd(g, q):
    with open(g.replace(".jsonl", ".bin"), "rb") as f: f.seek(q["off"]); return zlib.decompress(f.read(q["len"]))


print("pictures", len(jobs), "of them key pictures", a, flush=True); random.Random(3).shuffle(jobs); t0 = say = time.time(); n = collections.Counter(); out = open(D / "seeds.jsonl", "w")
for i in range(0, len(jobs), 64):
    b = jobs[i:i + 64]; fb = [j[3]() for j in b]; n["pictures"] += len(b)
    for s, k, en in PR:
        n["eval"] += len(en) * len(b)
        for x in writes(E, [s], fb, sorted(en), th):
            n["writes"] += 1
            for t, d in fits(x):
                n[t] += 1; n[t + " < 0x400"] += abs(d) < 0x400; n[t + " AT"] += d == 0
                if abs(d) < 0x4000: out.write(json.dumps(dict(t=t, d=d, pic=b[x[1]][0], r0=b[x[1]][1], cam=b[x[1]][2], st=k, end=x[2], ln=x[4], w=W[k, x[2]])) + "\n")
                if d == 0: print("PLACE", t, b[x[1]][0], k, hex(x[2]), x[4], "weight %.5f" % W[k, x[2]], flush=True)
    if time.time() - say > 30: say = time.time(); out.flush(); print(round(say - t0), dict(n), flush=True)
    if time.time() - t0 > secs: break
print("RESULT", round(time.time() - t0), dict(n))
