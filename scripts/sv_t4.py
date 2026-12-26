"""S-18 test 4: writes near the target by entry address of the derailed handler (stored S-11 pictures x cm states x cm list ends).  python scripts/sv_t4.py <step over pictures> <threads>"""
import collections, glob, sys, time
from sv_lib import *
import ctypes as C
def ev(E, ids, fbs, ends, th, lo, hi, mx=400000):
    o, t = (C.c_uint32 * (18 * mx))(), (C.c_uint64 * 1)(); n = E.d.sv_ev((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), arr(ends), len(ends), 500, 30000, lo, hi, o, mx, th, t)
    return np.frombuffer(o, "<u4").reshape(-1, 18)[:min(n, mx)].copy(), t[0]
if __name__ == "__main__":
    t0 = time.time(); step, th = int(sys.argv[1]), int(sys.argv[2]); E = evaluator(); S, X, J = cmsounds()
    ks = [k for k, _ in S.most_common(24)]; name = {state(E, k): k for k in ks}; ids = list(name); ends = sorted(e for e, _ in X.most_common(70))
    files = sorted(glob.glob(str(ROOT / "runs/ss/strips.13*.jsonl"))); tot, rows, batch, np_ = 0, [], [], 0
    def go():
        global tot
        r, n = ev(E, ids, [b[1] for b in batch], ends, th, 0x300000, 0x360000); tot += n; r[:, 1] += np_; rows.append(r)
    for q in strips(files, step):
        batch.append(q)
        if len(batch) == 64: go(); np_ += 64; batch = []
    R = np.concatenate(rows); np.save(D / "ev4.npy", R); print("pictures", np_, "evals", tot, "events 0x300000-0x35FFFF", len(R), round(time.time() - t0), "s", flush=True)
    U = np.unique(R[:, 3:17], axis=0); print("different (address, shape, data)", len(U));
    for lo, hi, nm in ((0x300000, 0x360000, "wide"), (0x32C000, 0x32F000, "near")):
        q = U[(U[:, 0] >= lo) & (U[:, 0] < hi)]; print(nm, len(q), "shapes", collections.Counter(zip(q[:, 1].tolist(), q[:, 2].tolist())).most_common(8))
        c = collections.Counter(hex(x & 0xFFC) for x in q[:, 5].tolist()); print("  entry", c.most_common(40))
        z = q[(q[:, 1] == 32) & (q[:, 2] == 0)]; f = z[(z[:, 7] >> 24 == 0) & (z[:, 9] >> 24 == 0) & (z[:, 11] >> 24 != 0)]; print("  32 bytes", len(z), "data fits (578)", len(f), "entries", collections.Counter(hex(x) for x in f[:, 5].tolist()).most_common(12)); g = z[(z[:, 8] >> 24 == 0) & (z[:, 10] >> 24 == 0) & (z[:, 12] >> 24 != 0)] if z.shape[1] > 12 else []; print("  data fits (570)", len(g))
