"""Explain the first derailed sound task of a stage select run from the two traces (glitch_trace_cm.py plain, glitch_deep_cm.py). Reads files only.
    python scripts/glitch_show_direct.py <plain.json> <deep.pkl>"""
import collections, json, pickle, struct, sys
r = json.load(open(sys.argv[1]))
print({k: r[k] for k in ("first_vi", "first_poll", "list", "pixel", "sound_mode", "flags")})
peak = max(r["track"] + r["frames"], key=lambda t: abs(t["vel"]))
print("peak speed", peak["vi"], peak["vel"])
seen = {}
for t in r["track"] + r["frames"]:
    seen.setdefault(t["poll"], t)
B = [(0x8000, "A"), (0x4000, "B"), (0x2000, "Z"), (0x1000, "Start"), (0x20, "L"), (0x10, "R"), (8, "Cup"), (4, "Cdown"), (2, "Cleft"), (1, "Cright")]
for p in sorted(seen)[-60:]:
    t = seen[p]
    w = int(t["input"] or "0", 16) >> 16
    print(p, t["vi"], "+".join(n for b, n in B if w & b), t["act"], t["vel"], t["cam_space"], t["pos"])
for f in r["frames"][:24]:
    for n in f["notes"]:
        print("note", f["vi"], n["note"], n["addr"], n["pan_left"], n["pan_right"], n["index"])
    for t in f["tasks"]:
        print("task", f["vi"], t["task"], "odd", t["odd_first"][:2], "writes", t["writes_after"][:6], "beyond 4 MB", t["reads_beyond_4mb"])
d = pickle.load(open(sys.argv[2], "rb"))
st, a, b = d["st"], d["ram0"], d["ram1"]
task = next(c[8] for c in st["cmds"] if c[3] == 0)
c = [x for x in st["cmds"] if x[8] == task]
z = [i for i, x in enumerate(c) if x[3] == 0]
print("task", task, "dispatches", len(c), "zero handlers", len(z), "wipes", [[hex(v) for v in x[1:3]] for x in c if x[1] >> 24 == 2 and x[2] & 0xFFFF > 0x1000])
print("last dispatches", [[x[0]] + [hex(v) for v in x[1:8]] for x in c[-3:]])
print("moments", [(n, i) for n, i, _ in st["mems"]])
if st["wr"]:
    n, g = st["wr"]
    print("write after instruction", n, "from last dispatch", n - c[-1][0], "regs", {i: hex(v) for i, v in enumerate(g) if v})
    pcs = collections.Counter(p for i, p, _ in st["trail"] if i > c[-1][0])
    print("instructions since last dispatch", sum(pcs.values()), "entry", [hex(p) for i, p, _ in st["trail"] if i > c[-1][0]][:12], "distinct", len(pcs), "most run", [(hex(p), k) for p, k in pcs.most_common(4)])
R = int(r["list"]["row"], 16)
for o in (0, 2, 4, 6):
    print("row", hex(o), a[R + o:R + o + 2].hex())
for base in (0x32D560, 0x32D580, 0x32D5A0):
    print(hex(base), a[base:base + 32].hex(" ", 4), "->", b[base:base + 32].hex(" ", 4))
