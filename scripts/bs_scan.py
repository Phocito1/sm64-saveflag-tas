"""S-10: offline scan of the stored pictures (runs/fast/pics.*) with the RSP states and list ends seen on their kind of plan. Logs every write, not only save-flag hits.
    python scripts/bs_scan.py <seconds> <threads> [skip kinds]     -> runs/bs/writes.npy (structured), runs/bs/scan.json"""
import collections, ctypes as C, glob, json, sys, time, zlib
import numpy as np
import fast_lib as L
secs, th = float(sys.argv[1]), int(sys.argv[2])
D, O, t0 = L.P.ROOT / "runs/fast", L.P.ROOT / "runs/bs", time.time()
E = L.Eval.__new__(L.Eval)
L.P.DLL = "external/bs/bs_eval.dll"
E.ev = L.P.Eval(); E.d = E.ev.d
E.ev.add(*L.P_first())
J, B = L.joint(), L.buffers()
PICS, seen = collections.defaultdict(list), set()
for p in sorted(glob.glob(str(D / "pics.*.jsonl"))):
    with open(p, "rb") as h, open(p.replace(".jsonl", ".bin"), "rb") as b:
        for l in h:
            if l.endswith(b"\n"):
                q = json.loads(l)
                if q["fam"] in J and (q["pic"], q["fam"]) not in seen:
                    seen.add((q["pic"], q["fam"])); b.seek(q["off"]); PICS[q["fam"]].append((q["pic"], b.read(q["len"])))
ids, names, tot, picid, jobs = {}, {}, collections.Counter(), [], []
for fam, v in PICS.items():
    S, X, _ = J[fam]
    ks = sorted(S, key=S.get, reverse=True)[:500]
    for k in ks:
        if k not in ids:
            try: ids[k] = E.load((D / "jstates" / f"{k}.z").read_bytes()); names[ids[k]] = k
            except Exception: pass
    for a in range(0, len(v), 24):
        for buf in (0, 1):
            g = [ids[k] for k in ks if k in ids and buf in B[k]]
            ends = sorted(e for e in X if (e > 0x1D4000) == buf)
            if g and ends: jobs.append((fam, a, g, ends))
import random
random.Random(1).shuffle(jobs)
print("kinds", {f: len(v) for f, v in PICS.items()}, "states", len(ids), "jobs", len(jobs), "load s", round(time.time() - t0), flush=True)
t1, say, done = time.time(), 0, 0
for fam, a, g, ends in jobs:
    if time.time() - t1 > secs: break
    sub = PICS[fam][a:a + 24]; t = (C.c_uint64 * 4)()
    base = len(picid); picid += [(x[0], fam) for x in sub]
    E.d.bs_scan((C.c_int * len(g))(*g), len(g), b"".join(zlib.decompress(x[1]) for x in sub), len(sub), base, (C.c_uint32 * len(ends))(*ends), len(ends), 512, 30000, th, t)
    done += 1
    for n, x in zip(("eval", "break", "spray", "writes"), t): tot[n] += x
    if time.time() - say > 60: say = time.time(); print(round(say - t1), "jobs", done, dict(tot), "distinct", E.d.bs_size(), flush=True)
dt = np.dtype([(n, "<u4") for n in ("dram", "len", "count", "n", "pic", "state", "end", "why", "blocks", "idx")] + [("data", "u1", 32)])
o = np.zeros(E.d.bs_size(), dt)
E.d.bs_get(o.ctypes.data_as(C.c_void_p))
np.save(O / "writes.npy", o)
json.dump(dict(tot=dict(tot), jobs=done, of=len(jobs), pics=picid, states=names), open(O / "scan.json", "w"))
print("RESULT jobs", done, "of", len(jobs), dict(tot), "distinct", len(o), "pictures", len(set(picid)), flush=True)
