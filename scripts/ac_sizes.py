"""S-09 step 1: audio buffer sizes and length reads of two captures, from power-on on.  python scripts/ac_sizes.py <pkl a> <pkl b> ..."""
import pickle, sys, collections
Q = [pickle.load(open(p, "rb")) for p in sys.argv[1:]]
S = []
for p, q in zip(sys.argv[1:], Q):
    b = [x for x in q["ev"] if x[0] == 4]
    r = [x for x in q["ev"] if x[0] == 5]
    S.append((b, r))
    print(p, "buffers", len(b), "length reads", len(r), "sizes", sorted(collections.Counter(x[3] // 4 for x in b).items()), "derail", q["first"] and q["first"]["vi"])
a = S[0]
for p, s in zip(sys.argv[2:], S[1:]):
    print("==", p, "against", sys.argv[1])
    for name, k, w in (("length read", 1, 2), ("buffer size (samples)", 0, 3)):
        d = [i for i in range(min(len(a[k]), len(s[k]))) if a[k][i][w] != s[k][i][w]]
        print(" ", name, "different", len(d), "of", min(len(a[k]), len(s[k])), "first at #", d[:1], "vi", a[k][d[0]][-1] if d else None)
        if d:
            i = d[0]
            print("     A", a[k][i], "time", a[k][i][1], " B", s[k][i], "time", s[k][i][1], "same time", a[k][i][1] == s[k][i][1])
    # samples given to the chip in the last n buffers before the end of the record
    for n in (10, 40, 100, 400, 1000):
        print("   samples in the last", n, "buffers", sum(x[3] // 4 for x in a[0][-n:]), sum(x[3] // 4 for x in s[0][-n:]))
