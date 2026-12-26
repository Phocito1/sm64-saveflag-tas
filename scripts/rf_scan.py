"""S-12 step 2: offline scan (no emulator): every stored picture of S-01 x common RSP states x EVERY list end of both audio list buffers. Which pictures can write the fast kind of flags at all?
    python scripts/rf_scan.py <seconds> <threads> <states per kind and buffer>     -> runs/rf/scan.jsonl (key hits), resumable (scan.done)"""
import collections, glob, json, os, sys, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
D = L.P.ROOT / "runs/rf"
secs, th, top = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
t0, E = time.time(), L.Eval()
E.ev.add(*L.P_first())
J, B = L.joint(), L.buffers()
PICS, seen = collections.defaultdict(list), set()
for p in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    with open(p, "rb") as h, open(p.replace(".jsonl", ".bin"), "rb") as b:
        for l in h:
            if l.endswith(b"\n"):
                q = json.loads(l)
                if q["pic"] not in seen and q["fam"] in J:
                    seen.add(q["pic"]); b.seek(q["off"]); PICS[q["fam"]].append((q["pic"], b.read(q["len"])))
ENDS = [list(range(0x1D1D80, 0x1D2180, 8)), list(range(0x1D4F80, 0x1D5580, 8))]
done = set(map(tuple, json.load(open(D / "scan.done")))) if (D / "scan.done").exists() else set()
jobs = [(a, f, buf) for f in PICS for a in range(0, len(PICS[f]), 64) for buf in (0, 1)]
import random
random.Random(1).shuffle(jobs)
print({f: len(v) for f, v in PICS.items()}, "jobs", len(jobs), flush=True)
ST = {}
for f in PICS:
    S = J[f][0]
    for buf in (0, 1):
        ST[f, buf] = [(k, E.load((L.P.ROOT / "runs/fast/jstates" / f"{k}.z").read_bytes())) for k in sorted((k for k in S if buf in B[k]), key=S.get, reverse=True)[:top]]
n, say, out = collections.Counter(), 0, open(D / "scan.jsonl", "a")
for a, f, buf in jobs:
    if (a, f, buf) in done or time.time() - t0 > secs or not ST[f, buf]:
        continue
    sub, st = PICS[f][a:a + 64], ST[f, buf]
    name = {i: k for k, i in st}
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for h in L.cells(E, [i for _, i in st], [zlib.decompress(x[1]) for x in sub], ENDS[buf], th, most=20000):
        by[h[1]][h[2], f"{h[7]:08x}", L.stars(h[5:])[1]].append((name[h[0]], h[4]))
    n["cells"] += len(st) * len(sub) * len(ENDS[buf]); n["pictures x buffers"] += len(sub)
    for j, hs in by.items():
        n["pictures with a key place"] += 1
        for (e, fl, s), v in hs.items():
            fast = bool(int(fl, 16) & 0x200 and s < 50)
            n["places"] += 1; n["fast places"] += fast
            out.write(json.dumps(dict(pic=sub[j][0], fam=f, buf=buf, end=hex(e), flags=fl, stars=s, fast=fast, share=round(len(v) / len(st), 2), blocks=v[0][1], st=[k for k, _ in v][:6])) + "\n")
            if fast: print("FAST", sub[j][0], f, hex(e), fl, s, "states", len(v), "of", len(st), "blocks", v[0][1], flush=True)
    out.flush(); done.add((a, f, buf)); json.dump(sorted(done), open(D / "scan.done", "w"))
    if time.time() - say > 60:
        say = time.time(); print(round(say - t0), "jobs", len(done), "of", len(jobs), dict(n), flush=True)
print("RESULT", len(done), "of", len(jobs), dict(n), round(time.time() - t0), flush=True)
