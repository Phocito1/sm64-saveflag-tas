"""S-18 test 14: does the usual limit of the RSP model (30,000 instructions per task) hide real writes? A RESAMPLE with a grey count pixel (0x4a0d) needs about 80,000. Same pictures, limits 30,000 / 100,000 / 400,000.  python scripts/sv_t14.py <pictures>"""
import collections, ctypes as C, random, sys, time
from sv_lib import *
from sv_t13 import *
def ev2(E, ids, fbs, ends, th, lo, hi, limit, mx=400000):
    o, t = (C.c_uint32 * (18 * mx))(), (C.c_uint64 * 1)(); n = E.d.sv_ev((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), arr(ends), len(ends), 500, limit, lo, hi, o, mx, th, t); return np.frombuffer(o, "<u4").reshape(-1, 18)[:min(n, mx)].copy(), t[0]
if __name__ == "__main__":
    E = evaluator(); S, X, J = cmsounds(); ids = [state(E, S.most_common(1)[0][0])]; rows = famrows(); random.Random(2).shuffle(rows); fbs = [famfb(*q) for q in rows[:int(sys.argv[1])]]; old = None
    for lim in (30000, 100000, 400000, 1500000):
        t = time.time(); r, n = ev2(E, ids, fbs, ENDS.tolist(), 5, 0x200000, 0x3FFFFF, lim); one = r[(r[:, 4] <= 64)]; k = {(x[1], x[2], x[3], x[4]) for x in one.tolist()}
        print("limit", lim, "evals", n, "events", len(r), "rows up to 64 bytes", len(one), "in bank 32", int((one[:, 3] >> 16 == 0x32).sum()), "entry 87c-890", int(((one[:, 8] >= 0x87c) & (one[:, 8] <= 0x890)).sum()), "new against the first limit", len(k - (old or k)), round(time.time() - t, 1), "s", collections.Counter(hex(v) for v in one[:, 8].tolist()).most_common(8), flush=True); old = old or k
