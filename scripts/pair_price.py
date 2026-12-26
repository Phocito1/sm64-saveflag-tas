"""N-06 price: natural pictures x every list end x every RSP state seen, offline.
    python scripts/pair_price.py <threads> <run dir> ...     pictures: runs/tol/farm.10?.jsonl plus the run dirs; states: the run dirs (power-on records)
A hit = one picture and one list end, for as many RSP states as agree. States agree when the address hangs on pixels only."""
import collections
import ctypes as C
import glob
import json
import sys
import time
import zlib
import pair_lib as P
P.DLL = "external/pair/pair_eval2.dll"
ELO, EHI = 0x1D1E00, 0x1D2400


def pictures(own):
    pics = dict(own)
    for g in sorted(glob.glob(str(P.ROOT / "runs/tol/farm.10?.jsonl"))):
        for l in open(g):
            if l.startswith('{"pic"'):
                q = json.loads(l)
                if q["pic"][:8] not in pics:
                    pics[q["pic"][:8]] = bytes(640 * 158) + zlib.decompress(bytes.fromhex(q["strip"])) + bytes(P.FBN - 640 * 196)
    return pics


def states(ev, dirs):
    """Distinct RSP states apart from the list end."""
    S, n, own = {}, 0, {}
    for d in dirs:
        for r in P.load(ev, P.ROOT / "runs/pair" / d).values():
            if r.derail and r.pic != "14e764bc":
                own[r.pic] = r.fb
            if r.derail and r.id >= 0 and 0x1D0000 < r.end < 0x1D4000:
                n += 1
                a, v = (C.c_uint32 * 32)(), (C.c_int16 * 256)()
                ev.d.pe_regs(r.id, a, v)
                a = list(a)
                a[2] -= r.end
                a[28] -= r.end
                S.setdefault((tuple(a), tuple(v)), []).append(r)
    return S, n, own


if __name__ == "__main__":
    ev, t0 = P.Eval(), time.time()
    S, n, own = states(ev, sys.argv[2:])
    print("power-on records", n, "distinct RSP states apart from the list end", len(S), "most common", sorted((len(v) for v in S.values()), reverse=True)[:12])
    print("distinct register sets", len({k[0] for k in S}), "distinct vector sets", len({k[1] for k in S}))
    pics = pictures(own)
    names, F, ids = list(pics), list(pics.values()), [v[0].id for v in S.values()]
    h, t = ev.ends(ids, F, ELO, EHI, 0x200000, 0x20FFFF, threads=int(sys.argv[1]))
    print("pictures", len(F), "list ends", (EHI - ELO) // 8 + 1, "evaluations", t, "seconds", round(time.time() - t0))
    A = collections.defaultdict(set)                       # (picture, end, address) -> states
    for s, p, e, a, l, why, k in h:
        if l == 32:
            A[p, e, a].add(s)
    many = {q: v for q, v in A.items() if len(v) >= .5 * len(ids)}
    print("bank 0x20, 32-byte writes: (picture, end, address)", len(A), "| given by at least half of the states (pixels only)", len(many),
          "| distinct addresses of those", len({q[2] for q in many}), "| (picture, end)", len({q[:2] for q in many}))
    low = [q[2] & 0xFFFF for q in A]
    print("low halves by 0x1000, all", sorted(collections.Counter(x >> 12 for x in low).items()))
    print("low halves by 0x1000, pixels only", sorted(collections.Counter((q[2] & 0xFFFF) >> 12 for q in many).items()))
    near = sorted((q[2], names[q[0]], q[1], len(v)) for q, v in A.items() if 0x207000 <= q[2] < 0x208000)
    print("0x207000-0x207FFF:", len(near), [(hex(a), n, hex(e), c) for a, n, e, c in near[:60]])
    key = [q for q in A if P.KEY[0] <= q[2] <= P.KEY[1]]
    print("KEY HITS", [(names[p], hex(e), hex(a), len(A[p, e, a])) for p, e, a in key])
