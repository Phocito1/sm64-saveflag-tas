"""S-18: which RSP states and list ends really occur in the console model cm (recorded by the cs track: runs/cs/joint/cm0.*, runs/cs/agree.*). Read only.  python scripts/sv_states.py"""
import collections, glob, json, sys
S, X, SX, N, HD = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), 0, collections.Counter()
for g in glob.glob("runs/cs/joint/cm0.*.jsonl"):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l); N += 1
            for e, k, _ in j["s"]: S[k] += 1; X[e] += 1; SX[k][e] += 1
print("variants", N, "sounds", sum(S.values()), "states", len(S), "ends", len(X))
for k, v in S.most_common(40): print(k, v, len(SX[k]), [(hex(e)[-4:], c) for e, c in SX[k].most_common(8)])
print("ends", [(hex(e)[-4:], c) for e, c in X.most_common(60)])
print("buffer 0", sum(v for e, v in X.items() if e < 0x1D4000), "range", hex(min(X)), hex(max(e for e in X if e < 0x1D4000)), "buffer 1", sum(v for e, v in X.items() if e > 0x1D4000))
