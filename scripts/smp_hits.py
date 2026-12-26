"""Read the hit lines of the enumeration logs: python scripts/smp_hits.py <log>...   (only writes that start a row at 0x33B238-0x33B250)"""
import re, sys, collections
for f in sys.argv[1:]:
    c = collections.Counter(); single = []
    for line in open(f):
        if not line.startswith(("window", "PAYLOAD", "ZERO")): continue
        tag, rest = line.split(" cls ", 1)
        ws = [(int(a, 16), int(l, 16), int(n), int(s, 16), d) for a, l, n, s, d in re.findall(r"W([0-9a-f]{6})<[0-9a-f]+ l([0-9a-f]+) c(\d+) s([0-9a-f]+) ([0-9a-f]*)", line)]
        best = None
        for w in ws:
            for r in range(w[2] + 1):
                a = w[0] + r * (w[1] + w[3])
                if 0x33B238 <= a <= 0x33B250 and a + w[1] > 0x33B250:
                    k = "one row" if w[2] == 0 else f"{w[2] + 1} rows"
                    best = min(best or (999,), (w[2], r, a, w))
        head = rest.split("|")[0]
        c[tag, "single row" if best and best[0] == 0 else "2-16 rows" if best and best[0] < 16 else "many rows" if best else "covering"] += 1
        if best and best[0] < 16 or tag.startswith("PAYLOAD"):
            if best: single.append((tag, head, hex(best[2]), "len", hex(best[3][1]), "rows", best[3][2] + 1, best[3][4], "writes in run", len(ws), "distinct", len({w[0] for w in ws})))
            else: single.append((tag, head, "no row start", len(ws)))
    print(f, dict(c))
    for s in single[:60]: print("  ", *s)
