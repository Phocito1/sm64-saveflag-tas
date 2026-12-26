"""S-19: which address distances do the leads of the guides have?  python scripts/sr_leads.py"""
import collections, glob, json
C = collections.defaultdict(collections.Counter)
for g in glob.glob("runs/sr/leads.*.json"):
    for q in json.load(open(g)): C[q["t"], hex(q["end"])[-4:], q["st"][:4]][q["d"]] += 1
for k, v in sorted(C.items(), key=lambda x: min(abs(d) for d in x[1]))[:40]: print(k, [(hex(d), c) for d, c in sorted(v.items(), key=lambda x: abs(x[0]))[:12]])
R = collections.Counter(d % 0x40 for v in C.values() for d in v); print("d mod 0x40", {hex(k): v for k, v in R.most_common()})
