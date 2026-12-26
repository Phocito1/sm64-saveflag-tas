"""S-03: BizHawk rows (rob_bizhawk.exe rows) against a recording of our build: first different AI buffer size.   python scripts/rob_bhrows.py <rows.log> <rec.pkl> .."""
import pickle
import sys


def sizes(rows):
    """[(vi, timer, frame count, size of the buffer just written)] one per audio frame; rows = (vi, polls, timer, count, random, l0, l1, l2, index)"""
    out = []
    for a, b in zip(rows, rows[1:]):
        for i in range(3):
            if a[5 + i] != b[5 + i] or (b[3] != a[3] and b[8] == i):
                out.append((b[0], b[2], b[3], b[5 + i]))
                break
    return out


bh = [tuple(int(v) for v in l.split()) for l in open(sys.argv[1]) if l[0].isdigit()]
lv = lambda r, t: next((q[0] for q in r if q[2] >= t), None)
by = lambda r: {(q[2], q[3]): q for q in r}
print("BizHawk rows", len(bh), "VI of timer 1, 229, 1000, 1918, 2300:", [lv(bh, t) for t in (1, 229, 1000, 1918, 2300)])
for f in sys.argv[2:]:
    r = [tuple(q[:9]) for q in pickle.load(open(f, "rb"))["rows"]]
    print("==", f, [lv(r, t) for t in (1, 229, 1000, 1918, 2300)])
    a, b = by(bh), by(r)
    k = sorted(set(a) & set(b), key=lambda q: a[q][0])
    d = next((q for q in k if a[q][5:8] != b[q][5:8]), None)
    print("  first (timer, audio frame) with other AI buffer sizes:", d, a.get(d), b.get(d), "| equal at", sum(a[q][5:8] == b[q][5:8] for q in k), "of", len(k))
    s, t = {}, {}
    for q in bh:
        s.setdefault(q[2], q)
    for q in r:
        t.setdefault(q[2], q)
    c = sorted(set(s) & set(t))
    print("  audio frame count minus ours at timers", {x: s[x][3] - t[x][3] for x in (1, 100, 171, 229, 1000, 1917, 1918, 2000, 2300) if x in s and x in t}, "| random equal at", sum(s[x][4] == t[x][4] for x in c), "of", len(c),
          "| audio frame parity equal at", sum((s[x][3] - t[x][3]) % 2 == 0 for x in c))
