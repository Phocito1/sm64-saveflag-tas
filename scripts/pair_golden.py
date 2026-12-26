"""N-06: (picture, list end) places where the low half of the write address is right (0x76F0 to 0x7708) and only the bank depends on the sound.
There, every other sound with the same list end is a new throw with a chance of about 1 in 256.
    python scripts/pair_golden.py <threads> <run dir> ..."""
import collections
import sys
import time
import pair_lib as P
P.DLL = "external/pair/pair_eval2.dll"
from pair_price import states, pictures, ELO, EHI

if __name__ == "__main__":
    ev, t0 = P.Eval(), time.time()
    S, n, own = states(ev, sys.argv[2:])
    pics = pictures(own)
    N, F, ids = list(pics), list(pics.values()), [v[0].id for v in S.values()]
    h, t = ev.ends(ids, F, ELO, EHI, 0x76F0, 0x7708, mask=0xFFFF, threads=int(sys.argv[1]))
    G = collections.defaultdict(dict)
    for s, p, e, a, l, why, k in h:
        if l == 32:
            G[p, e][s] = a
    print("states", len(ids), "pictures", len(F), "evaluations", t, "hits on the low half", len(h), "places (picture, end)", len(G), "seconds", round(time.time() - t0))
    w = sorted(((len({a >> 16 for a in v.values()}), len(v), N[p], hex(e), sorted({hex(a) for a in v.values()})[:8]) for (p, e), v in G.items()), reverse=True)
    print("banks per place", sorted(collections.Counter(x[0] for x in w).items()), "states per place", sorted(collections.Counter(x[1] for x in w).items()))
    for x in w[:60]:
        print(x)
