"""S-20: other handlers with few register needs. Runs the full RSP model (external/sv/sv_eval.dll of S-18, read only) on random stored pictures in the sound states of cm and asks for every handler address: is the write address = pixel sum S + constant, and is the source program memory?
S = word at DMEM 0x320 + 4 * (w1 >> 24) plus w1 & 0xFFFFFF, as in cmd_SAVEBUFF.
    python scripts/pc_hand.py <pictures> <threads> <states>    -> runs/pc/hand.json"""
import random, sys
A = sys.argv; sys.argv = A[:1]
import sv_lib as V
from sv_lib import L
import pc_lib as Q
from pc_lib import *
N, th, ns = int(A[1]), int(A[2]), int(A[3]); E = V.evaluator(); S, X, J = V.cmsounds(); n = sum(S.values()); print("states", len(S), "sounds", n, "top", [(k, round(v / n, 3)) for k, v in S.most_common(ns)], flush=True)
ids = [V.state(E, k) for k, _ in S.most_common(ns)]; ends = [e for e, v in X.most_common(60) if e < 0x1D4000]; rng = random.Random(11); P = []
for p in sorted(glob.glob(str(ROOT / "runs/fast/pics.*.jsonl"))):
    b = open(p.replace(".jsonl", ".bin"), "rb"); ls = [l for l in open(p) if l.endswith("\n")]
    for l in rng.sample(ls, min(len(ls), N // 70 + 1)): q = json.loads(l); b.seek(q["off"]); P.append(zlib.decompress(b.read(q["len"]))[:L.FBN].ljust(L.FBN, b"\0"))
print("pictures", len(P), "ends", len(ends), "FBN", hex(L.FBN), flush=True)
mx = 3000000; o = (C.c_uint32 * (18 * mx))(); t = (C.c_uint64 * 8)(); H = {}; tot = 0
b32 = lambda s, a: int.from_bytes(s[a:a + 4], "big")
for i in range(0, len(P), 64):
    fb = P[i:i + 64]; k = E.d.sv_ev(V.arr(ids), len(ids), b"".join(fb), len(fb), V.arr(ends), len(ends), 500, 30000, 0, 0x1000000, o, mx, th, t); tot += t[0]; a = np.frombuffer(o, "<u4", 18 * min(k, mx)).reshape(-1, 18)
    for r in a[a[:, 17] == 0]:                                          # first write of the task
        s = fb[r[1]]; R = int(r[2]) + 0x1FD808 - 0x3B5000; w1 = b32(s, R + 4); sm = (b32(s, R + ((0x320 + ((w1 >> 24) << 2) - 0x380) & 0xFFF)) + (w1 & 0xFFFFFF)) & 0xFFFFFF
        h = H.setdefault(int(r[8]), dict(n=0, d=collections.Counter(), sp=collections.Counter(), ln=collections.Counter(), st=collections.Counter()))
        h["n"] += 1; d = (int(r[3]) - (sm & 0xFFFFF8)) & 0xFFFFFF; h["d"][d - (1 << 24) if d >> 23 else d] += 1; h["sp"][int(r[7])] += 1; h["ln"][int(r[4]), int(r[5])] += 1; h["st"][int(r[0])] += 1
print("tasks", tot)
out = []
for pc, h in sorted(H.items()):
    d, c = h["d"].most_common(1)[0]
    if c >= .2 * h["n"] and h["n"] >= 5: out.append(dict(pc=hex(pc), n=h["n"], off=[(x, y) for x, y in h["d"].most_common(3)], sp=[(hex(x), y) for x, y in h["sp"].most_common(4)], ln=h["ln"].most_common(3), states=len(h["st"])))
for q in out: print(q)
json.dump(out, open(D / "hand.json", "w"))
