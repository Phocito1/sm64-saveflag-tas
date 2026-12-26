"""S-18 test 7: for each handler entry address: row offsets (bytes from the row R = list end + 0x1fd808) of the pixels that feed the address and bytes 4, 12, 20 of the 32-byte write. Several events per entry."""
import collections, glob, sys, time, random
from sv_lib import *
from sv_t4 import ev
t0 = time.time(); E = evaluator(); S, X, J = cmsounds(); per = int(sys.argv[1]); rng = random.Random(5)
A = [k for k, _ in S.most_common(12)]; ids = {k: state(E, k) for k in A}; nm = {v: k for k, v in ids.items()}
R = np.load(D / "ev4.npy")  # only to know the common entries
common = [e for e, _ in collections.Counter(np.unique(R[R[:, 4] == 32][:, [3, 8]], axis=0)[:, 1].tolist()).most_common(int(sys.argv[2]))]
files = sorted(glob.glob(str(ROOT / "runs/ss/strips.13*.jsonl"))); fbs = [fb for _, fb in strips(files, 700)]; ends = sorted(e for e, _ in X.most_common(40)); print("pictures", len(fbs), flush=True)
r, _ = ev(E, list(ids.values()), fbs, ends, 6, 0x2000, 0x400000); r = r[(r[:, 4] == 32) & (r[:, 5] == 0) & (r[:, 17] == 0)]; print("events", len(r), round(time.time() - t0), flush=True)
F0 = 320 * 160
for e in common:
    q = r[r[:, 8] == e];
    if not len(q): continue
    q = q[np.random.RandomState(1).permutation(len(q))[:per]]; T = {k: collections.Counter() for k in ("addr", "b4", "b12", "b20", "kill")}; ex = []; dist = collections.Counter()
    for x in q:
        fb, end = fbs[x[1]], int(x[2]); R0 = end + 0x1fd808 - 0x3B5000
        for val in (-0x0842, 1):
            s = sens(E, int(x[0]), fb, end, 0, F0, F0 + 320 * 41, val, 6); same = s[:, 1] == 32
            for k, m in (("kill", ~same), ("addr", same & (s[:, 0] != x[3])), ("b4", same & (s[:, 3] >> 24 != x[10] >> 24)), ("b12", same & (s[:, 5] >> 24 != x[12] >> 24)), ("b20", same & (s[:, 7] >> 24 != x[14] >> 24))):
                for z in np.nonzero(m)[0]: T[k][hex(2 * (F0 + int(z)) - R0)] += 1
                if k == "addr" and val < 0: ex += [int(s[z, 0]) - int(x[3]) for z in np.nonzero(m)[0]]
    small = sum(abs(d) < 0x1000 for d in ex); print(f"== entry {e:03x} events", len(q), "address steps", len(ex), "below 0x1000:", small, "| data", [f"{v:08x}" for v in q[0][9:17]], hex(q[0][3]), nm[int(q[0][0])][:4])
    for k in T: print("   ", k, len(T[k]), T[k].most_common(22))
print(round(time.time() - t0))
