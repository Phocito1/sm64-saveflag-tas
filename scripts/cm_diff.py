"""Rows that change between two Accu64 reports.  python scripts/cm_diff.py <old.txt> <new.txt>"""
import collections, sys
sys.argv, a = sys.argv[:1], sys.argv[1:]
import accu_report as R
x, y = R.load(a[0]), R.load(a[1])
N = {True: "pass", False: "FAIL", None: "skip"}
for n, r in zip(a, (x, y)):
    c = collections.Counter(N[v[0]] for v in r.values())
    print(n, dict(c))
for i in sorted(set(x) | set(y)):
    p, q = x.get(i), y.get(i)
    if p is None or q is None or p[0] != q[0]:
        print(i, p and N[p[0]], "->", q and N[q[0]], p and p[2], q and q[2], (q or p)[3])
