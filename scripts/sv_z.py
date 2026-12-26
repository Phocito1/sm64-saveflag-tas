"""S-18: same interface as sr_lib.py (S-19), but data in runs/sv and the RSP model with a limit of 120,000 instructions (30,000 hides two thirds of the full RESAMPLE writes, sv_t14.py)."""
from sv_lib import *
from sv_t14 import ev2
ROW0, ROW1 = 158, 200; TA, TM = 0x32D588, 0x32D578
for q in ("base", "joint", "jstates"): (D / q).mkdir(exist_ok=True)
def full(s): return bytes(640 * ROW0) + s + bytes(L.FBN - 640 * ROW0 - len(s))
def writes(E, ids, fbs, ends, th=1, lo=0x328000, hi=0x334000):
    """(state id, picture, list end, address, row length, count, skip, bytes 4 12 20 28)"""
    r, _ = ev2(E, ids, fbs, ends, th, lo, hi, 120000, 60000); return [(x[0], x[1], x[2], x[3], x[4], x[5], x[6], (x[10] >> 24) << 24 | (x[12] >> 24) << 16 | (x[14] >> 24) << 8 | x[16] >> 24) for x in r.tolist()]
def fits(x):
    v, ln = x[7], x[4]
    if x[5] or ln not in (8, 32): return []
    a, b, c, d = v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255
    if ln == 8: return [("A", x[3] - TA)] if a else []
    r = []
    if a: r.append(("A", x[3] - TA))
    if not a and b and not d: r.append(("a", x[3] - (TA - 8)))
    if not a and not b and c: r.append(("M", x[3] - TM))
    return r
def pairs(E, states=30, lim=0.0):
    S, X, SX = cmsounds(); n = sum(S.values()); out = []
    for k, v in S.most_common(states):
        en = {e: max(p * v / n / n, SX[k, e] / n) for e, p in X.items()}; en = {e: w for e, w in en.items() if w >= lim and e < 0x1D4000}
        if en: out.append((state(E, k), k, en))
    return out, S, X, SX, n
