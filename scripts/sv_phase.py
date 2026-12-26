"""S-18: which idle delay d (polls at the elevator) gives the same list end and RSP state in ALL 12 phases of S-16? The same tails behind every d. SEARCH ONLY (states, no RAM write, L2).
    RF_HEAD=1.14 python scripts/sv_phase.py <seconds> <part> <parts>   -> runs/sv/phase.<part>.jsonl (resumable)"""
import collections, glob, hashlib, json, os, sys, time, zlib
os.environ.setdefault("RF_HEAD", "1.14")
import cs_lib as S
from cs_lib import F, n64, sym
import sv_z as Z
from sv_z import D
from sr_bases import PH
S.D = D; R = S.R; secs, a, b = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); HH, H, ST = F.H0, F.HEAD, 2188; E = Z.evaluator(); w = S.Con("cm0"); t0 = time.time(); f = D / f"phase.{a}.jsonl"
done = {json.loads(l)["d"] for g in glob.glob(str(D / "phase.*.jsonl")) for l in open(g) if l.endswith("\n")}
T = []                                                               # tails: from the cs track's stored hits, all different plans
for g in sorted(glob.glob("runs/cs/hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j.get("head") == "1.14" and str(j["plan"]) not in [q[0] for q in T]: T.append((str(j["plan"]), [int(v, 16) for v in j["tail"]]))
T = [t for _, t in T[:4]]; print("tails", len(T), [len(t) for t in T], flush=True); out = open(f, "a"); DS = [13] + list(range(0, 61, 3)) + [d for d in range(61) if d % 3]


def end(ln, e):
    p = w.m; p.movie(e + [R] * 400)
    while p.polls < ln - 12: p.frame()
    p.dma_log(True)
    for _ in range(60):
        pre = (p.rdram(), p.rsp_mem(), p.read(p.u32(sym("gAudioTask")), 0x50)); p.frame()
        for x in p.dma_log(True):
            if x[4] == 255:
                i, k = E.add(pre)
                if i >= 0: E.d.fe_drop(i)
                return hex(x[1])[-5:], k
        if p.polls > ln + 3: return None


for d in DS[a::b]:
    if d in done: continue
    if time.time() - t0 > secs: break
    r = {}
    for s in PH:
        f = D / "base" / f"d_{F.HTAG}_{s}_{d}.z"; g0 = n64.ROOT / "runs/cs/base" / f.name; f = f if f.exists() or not g0.exists() else g0
        if not f.exists():
            B = w.base(HH, ST + 1, s); e = HH[:ST] + [0] * d + HH[ST:]; w.set(s); w.load(B); w.m.movie(e + [R] * 400)
            while w.m.polls < H + d - 1: w.m.frame()
            q = w.save(); g = f.with_suffix(f".{os.getpid()}"); g.write_bytes(zlib.compress(S.pickle.dumps(q), 1)); os.replace(g, f)
        st = S.pickle.loads(zlib.decompress(f.read_bytes())); w.set(s); r[s] = []
        for t in T: w.load(st); e = HH[:ST] + [0] * d + HH[ST:] + t; r[s].append(end(len(e), e))
    same = sum(r[s][i] == r["cm0"][i] for s in PH for i in range(len(T))); se = sum((r[s][i] or [0])[0] == (r["cm0"][i] or [1])[0] for s in PH for i in range(len(T)))
    out.write(json.dumps(dict(d=d, same=same, same_end=se, of=len(T) * len(PH), r=r)) + "\n"); out.flush(); print(d, "same end and state", same, "same end", se, "of", len(T) * len(PH), round(time.time() - t0), flush=True)
