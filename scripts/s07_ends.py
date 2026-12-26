import json, glob, collections
c = collections.Counter(); p = collections.Counter()
for f in glob.glob("runs/s07/rate/*.txt") + glob.glob("runs/s07/try22/po_*.txt"):
    l = open(f).read()
    e = l[l.index("END"):]
    d = e[e.index("[["):e.index("]]") + 2] if "[[" in e else None
    print(f[-20:], d and [ (q[0], q[1], hex(int(q[0],16)+int(q[1],16)) if q[1] else 0) for q in eval(d)[:1]], "derail", e.split("derail ")[1].split()[0])
