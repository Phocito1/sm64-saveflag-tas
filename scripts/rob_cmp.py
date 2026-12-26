"""S-03: first differences between recordings of rob_rec.py.   python scripts/rob_cmp.py <a.pkl> <b.pkl> [..]   (all compared with the first)"""
import pickle
import sys
A = [(p.split("rec_")[-1][:-4], pickle.load(open(p, "rb"))) for p in sys.argv[1:]]
MS = 187500.0                                     # clocks per ms


def tasks(r):
    out, st = [], {}
    for v, k, t, a, b, c in r["ev"]:
        if k == 1:
            st[a] = (v, t, b, c)
        elif k == 2 and a in st:
            v0, t0, ty, ls = st.pop(a)
            out.append((ty, v0, t0, t - t0, ls))
    return out


def pick(r):
    E = r["ev"]
    return dict(ai=[(v, t, b) for v, k, t, a, b, c in E if k == 4], left=[(v, t, a, b) for v, k, t, a, b, c in E if k == 5], pi=[(v, t, a, b, c) for v, k, t, a, b, c in E if k == 3], task=tasks(r))


P = {n: pick(r) for n, r in A}
n0, r0 = A[0]
for n, r in A:
    p, tk = P[n], P[n]["task"]
    au, gf = [x for x in tk if x[0] == 2], [x for x in tk if x[0] == 1]
    print(f"{n:16} PI DMAs {len(p['pi'])} audio tasks {len(au)} gfx tasks {len(gf)} AI buffers {len(p['ai'])} | first PI {p['pi'][0][1] / MS:.4f} ms, first RSP task {tk[0][2] / MS:.4f}, first AI buffer {p['ai'][0][1] / MS:.4f}",
          f"| audio task length ms mean {sum(x[3] for x in au) / len(au) / MS:.4f} gfx {sum(x[3] for x in gf) / len(gf) / MS:.4f}")
    lv = [(row[0], row[1], row[2], row[11]) for q, row in zip(r["rows"], r["rows"][1:]) if q[11] != row[11]]
    print("    level changes (vi, poll, timer, level)", lv)


def first(name, a, b, f):
    for i, (x, y) in enumerate(zip(a, b)):
        if f(x) != f(y):
            return f"{name}: #{i} {x} | {y}"
    return f"{name}: none in {min(len(a), len(b))}"


for n, r in A[1:]:
    a, b = P[n0], P[n]
    print(f"== {n0} against {n}")
    print("  ", first("PI DMA order (rom, ram, len)", a["pi"], b["pi"], lambda x: x[2:]))
    print("  ", first("PI DMA start time", a["pi"], b["pi"], lambda x: x[1]))
    for ty, w in ((1, "gfx"), (2, "audio")):
        x, y = [t for t in a["task"] if t[0] == ty], [t for t in b["task"] if t[0] == ty]
        print("  ", first(f"{w} task start time", x, y, lambda q: q[2]))
        print("  ", first(f"{w} task start time, more than 0.1 ms apart", x, y, lambda q: 0) if 0 else next((f"{w} start more than 0.1 ms apart: #{i} {u} | {v}" for i, (u, v) in enumerate(zip(x, y)) if abs(u[2] - v[2]) > MS / 10), f"{w} starts within 0.1 ms"))
        d = [v[3] - u[3] for u, v in zip(x[:400], y[:400])]
        print("  ", f"{w} task length difference, first 400: mean {sum(d) / len(d) / MS * 1000:.2f} us, min {min(d) / 187.5:.2f}, max {max(d) / 187.5:.2f} us")
    print("  ", first("AI buffer time", a["ai"], b["ai"], lambda x: x[1]))
    print("  ", first("AI length read value", a["left"], b["left"], lambda x: x[2]))
    print("  ", first("AI buffer SIZE", a["ai"], b["ai"], lambda x: x[2]))
    same = sum(x[2] == y[2] for x, y in zip(a["ai"], b["ai"]))
    print("   AI buffer sizes equal", same, "of", min(len(a["ai"]), len(b["ai"])))
    for i, w in ((9, "audio heap"), (10, "Mario"), (2, "game timer"), (3, "audio frame count"), (4, "audio random"), (11, "level")):
        print("  ", first(f"{w} per VI", r0["rows"], r["rows"], lambda x: x[i])[:330])
    T0, T1 = {}, {}
    for d, q in ((T0, r0), (T1, r)):
        for row in q["rows"]:
            d.setdefault(row[2], row)
    com = sorted(set(T0) & set(T1))
    print("   at equal game timer: Mario differs at", [t for t in com if T0[t][10] != T1[t][10]][:8], "of", len(com), "| VI offset at timers", {t: T1[t][0] - T0[t][0] for t in com if t in (1, 100, 171, 229, 1000, 1918, 2000, 2300, 2312)})
    print("   audio frame count minus: ", {t: T1[t][3] - T0[t][3] for t in com if t in (1, 100, 171, 229, 1000, 1918, 2000, 2300, 2312)}, "random equal", {t: T1[t][4] == T0[t][4] for t in com if t in (1, 100, 171, 229, 1000, 1918, 2300)})
