"""Dense pitch sweep: how does a stray write address move when the note's pitch changes by one step (1/32768)? Offline, dumps edited.
Classes for neighbouring steps that both write: same address, moved by less than 0x1000, moved further.   python scripts/pool/sweep.py <out.txt> <pkl:task> ..."""
import pathlib, pickle, struct, sys, zlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from check import Sim
s = Sim(); out = open(sys.argv[1], "w"); T = collections.Counter()
for arg in sys.argv[2:]:
    p, t = arg.rsplit(":", 1); q = pickle.load(open(p, "rb")); q = q["tasks"] if isinstance(q, dict) else q
    c = next(x for x in q if x["task"] + 1 == int(t)); ram = bytearray(zlib.decompress(c["ram"])); a, n = c["list"]; l = list(struct.iter_unpack(">II", ram[a:a + n])); normal = {b & 0xfffff8 for w, b in l if w >> 24 in (1, 3, 5, 6)}
    big = next(i for i, (w, b) in enumerate(l) if b & 0xFFFF > 0x600 and ((w >> 24 == 8 and not w >> 16 & 8) or w >> 24 in (2, 10)))
    env = max(i for i in range(big + 1) if l[i][0] >> 24 == 3); k = max(i for i in range(env) if l[i][0] >> 24 == 5); w = l[k][0]
    rows, C = [], collections.Counter()
    for step in range(-250, 251):
        r = ram; struct.pack_into(">I", r, a + 8 * k, (w & 0xFFFF0000) | (min(max((w & 0xFFFF) + step, 0), 0xFFFF)))
        s.load(bytes(r), c["dmem"], c["imem"]); why = s.run(0, 500000)
        x = tuple(dict.fromkeys(d[1] for d in s.log if d[0] and 0x8000 <= d[1] < 0x400000 and d[1] not in normal and not 0x1d7000 <= d[1] < 0x1d8e00))[:3]
        rows.append((step, why, x)); C[why] += 1
    struct.pack_into(">I", ram, a + 8 * k, w)
    for (_, _, x), (_, _, y) in zip(rows, rows[1:]):
        if x and y: C["same" if x[0] == y[0] else "near" if abs(x[0] - y[0]) < 0x1000 else "far"] += 1
        elif x or y: C["appears or goes"] += 1
    d = {x[0] for _, _, x in rows if x}
    dirty = {x[0] for _, why, x in rows if x and why == "BREAK"}
    print(pathlib.Path(p).stem[-14:], t, "big %08x" % l[big][1], "note pitch %04x" % (w & 0xffff), dict(C), "distinct addresses", len(d), "in ended runs", len(dirty), flush=True)
    T.update(C)
    print("TASK", arg, file=out)
    for r in rows: print("  %+d" % r[0], r[1], [hex(v) for v in r[2]], file=out)
print("ALL", dict(T))
