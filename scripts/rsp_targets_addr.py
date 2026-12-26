"""For handler addresses whose write address is not w1+segment, handler pixel or DMEM 0xfd0: find out where it comes from.
Rebuilds the random rows of rsp_targets.py (same seeds) and looks for the DMEM word that equals the address in every random row.

    python scripts/rsp_targets_addr.py <file.json>
"""
import collections
import json
import random
import struct
import sys

from rsp_targets_stats import ranges

j = json.load(open(sys.argv[1]))
by = collections.defaultdict(dict)
for t, name, done, writes, reads, info in j["out"]:
    by[t][name] = (done, writes, reads, info)


def row(name, t):
    rnd = random.Random(f"{name}/{t}")
    d = bytearray(b"".join(struct.pack(">H", rnd.getrandbits(16) | 1) for _ in range(2048)))
    struct.pack_into(">H", d, 0xC90 + 2 * (d[0] & 0x7F), rnd.getrandbits(4) << 12 | t | 1)
    return d


kind = collections.defaultdict(list)
data = collections.defaultdict(collections.Counter)
for t in sorted(by):
    r = [(n, q) for n, q in by[t].items() if n.startswith("rand") and q[1]]
    if len(r) < 5 or not all(q[0] for _, q in by[t].items() if _.startswith("rand")):
        continue
    adr = [q[1][0][0] & 0xFFFFF8 for _, q in r]
    if len(set(adr)) == 1:
        kind["constant %06x" % adr[0]].append(t)
        continue
    off = None
    for n, q in r:
        d = row(n, t)
        d2 = d + d[:8]
        s = {o for o in range(0, 4096, 2) if struct.unpack_from(">I", d2, o)[0] & 0xFFFFF8 == q[1][0][0] & 0xFFFFF8}
        off = s if off is None else off & s
    if off:
        kind["DMEM word " + ",".join("%03x" % ((o + 0x380) & 0xFFF) for o in sorted(off))].append(t)
    else:
        w = [q[3] for _, q in r]
        a = [((i["w1"] & 0xFFFFFF) + i["seg"]) & 0xFFFFF8 for i in w]
        p = [((i["pix"] ^ 0x8000) - 0x8000) & 0xFFFFF8 for i in w]
        kind["w1+segment" if a == adr else "handler pixel" if p == adr else "w1 only" if [i["w1"] & 0xFFFFF8 for i in w] == adr else "unresolved"].append(t)
    for _, q in r:
        data[t][q[1][0][1] & 0xFFF, q[1][0][2] + 8, q[1][0][3] + 1] += 1
for k, v in sorted(kind.items(), key=lambda q: -len(q[1])):
    print(f"{k:30s} {len(v):4d} targets {ranges(v)}")
    c = sum((data[t] for t in v), collections.Counter())
    print("       source dmem, bytes, rows:", [(hex(a), hex(b), n, k2) for (a, b, n), k2 in c.most_common(3)])
