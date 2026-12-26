"""Compare Accu64 text reports (made by scripts/accu_score.py).
    python scripts/accu_report.py <name=report.txt> [...] [ids=400-423,1574]
Uses the closing BEGIN..END block. Left out, as Accu64's docs/emulators.md advises for ares: 1243 1265 1266 1282 1283.
Pass = exact match, time inside the console range, expected fault, or an observation. A skipped test is counted apart."""
import collections, pathlib, re, sys
OUT = {1243, 1265, 1266, 1282, 1283}
BAD = re.compile(r"DIFFERENT|OUT|FAULT$|PENDING")


def s32(h):
    v = int(h, 16)
    return v - (1 << 32) if v >> 31 else v


def load(p):
    t = pathlib.Path(p).read_bytes().decode("latin1").replace("\r", "")
    i = t.rfind("ACCU64/1 BEGIN")
    if i < 0 or "ACCU64/1 END" not in t[i:]:
        return None
    rows = {}
    for l in t[i:].split("\n"):
        w = l.split(" ", 6)
        if len(w) >= 6 and w[0] == "ACCU64/1" and w[1].isdigit():
            kind, v = w[2], w[3:6]
            if kind.startswith("TIMING"):
                a, lo, hi = map(s32, v)
                good = lo <= a <= hi
            elif kind == "SKIPPED":
                good = None
            else:
                good = not (kind == "DIFFERENT" or kind == "FAULT" or kind == "PENDING")
            rows[int(w[1])] = (good, kind, v, w[6] if len(w) > 6 else "")
    return {k: v for k, v in rows.items() if k not in OUT}


if __name__ == "__main__":
    want = None
    reps = {}
    for a in sys.argv[1:]:
        k, v = a.split("=", 1)
        if k == "ids":
            want = set()
            for x in v.split(","):
                lo, _, hi = x.partition("-")
                want |= set(range(int(lo), int(hi or lo) + 1))
        else:
            reps[k] = load(v)
    kinds = collections.Counter(r[1] for x in reps.values() if x for r in x.values())
    print("kinds seen:", dict(kinds))
    for k, r in reps.items():
        if r is None:
            print(f"{k:8} no finished report")
            continue
        c = collections.Counter(x[0] for x in r.values())
        tm = [x for x in r.values() if x[1].startswith("TIMING")]
        print(f"{k:8} tests {len(r)} pass {c[True]} fail {c[False]} skipped {c[None]} | timing in range {sum(x[0] for x in tm)} of {len(tm)}")
    if want:
        reps = {k: v for k, v in reps.items() if v}
        print("\n" + "id".ljust(6) + "".join(k.ljust(30) for k in reps) + "test")
        for i in sorted(want):
            xs = [r.get(i) for r in reps.values()]
            if not any(xs):
                continue
            cell = []
            for x in xs:
                cell.append(("-" if not x else {True: "ok ", False: "BAD", None: "skip"}[x[0]] + " " + " ".join(h.lstrip("0") or "0" for h in x[2])).ljust(30))
            print(str(i).ljust(6) + "".join(cell) + next(x[3] for x in xs if x))
