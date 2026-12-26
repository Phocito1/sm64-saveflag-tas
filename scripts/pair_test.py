"""N-06 steps 2 and 3: fix pairs, predict them offline, compare with power-on runs.
    python scripts/pair_test.py fix1 <seed>       naive arm: 50 cameras x 50 late patterns, all sounds from ONE reference camera. Writes A_y.jsonl, A_pairs.jsonl
    python scripts/pair_test.py fix2 <seed>       corrected arm: the sound comes from a camera of the same sound class (class seen in the runs without late buttons)
    python scripts/pair_test.py predict <arm>     writes <arm>_pred.jsonl from picture and sound records only (run it BEFORE the pairs are played)
    python scripts/pair_test.py score <arm>"""
import collections
import json
import pathlib
import pickle
import random
import sys
from pair_late import patterns, press
import pair_lib as P
from pair_class import key
from pair_model import start
D = P.ROOT / "runs/pair"
BLACK = "14e764bc"


def jobs(*fs):
    return {j["name"]: j for f in fs for j in map(json.loads, open(D / f))}


def tag(s):
    return ".".join(map(str, s))


def table(ev, d):
    out = {}
    for f in sorted((D / d).glob("*.pkl")):
        r = P.Rec(ev, f)
        if r.derail:
            rec = pickle.load(open(f, "rb"))
            ram, _, _, lst = start(rec)
            r.k = key(ram, lst)
            out[r.name] = r
    return out


def put(name, rows):
    p = D / name
    if p.exists():
        raise SystemExit(f"{p} exists, not overwritten")
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))


def fix1(seed):
    rng, ev = random.Random(seed), P.Eval()
    J = jobs("c1.jsonl", "X.jsonl", "g1.jsonl")
    T = {**{("c1", k): r for k, r in table(ev, "c1").items()}, **{("X", k): r for k, r in table(ev, "X").items() if "010001" in k}}
    cams = [(d, k) for (d, k), r in T.items() if r.pic != BLACK and not k.endswith("_r2222")]
    first = [c for c in cams if c[0] == "c1"]
    rest = [c for c in cams if c[0] == "X"]
    cams = first + rng.sample(rest, max(0, 50 - len(first)))
    pats = rng.sample(patterns(53, 62), 50)
    ref = "x223613_6101_0001"
    XJ = {("c1", k): j for k, j in jobs("c1.jsonl").items()}
    XJ.update({("X", k): j for k, j in jobs("X.jsonl").items()})
    put("A_y.jsonl", [dict(name=f"ref+{tag(s)}", late=s, tail=press(J[ref]["tail"], s)) for s in pats])
    allp = [(c, s) for c in cams for s in pats]
    rows = []
    for i, (c, s) in enumerate(rng.sample(allp, 100)):
        rows.append(dict(name=f"A{i:03d}", pic=list(c), snd=["A_y", f"ref+{tag(s)}"], late=s, tail=press(XJ[c]["tail"], s)))
    put("A_pairs.jsonl", rows)
    print("cameras", len(cams), "patterns", len(pats), "pairs", len(rows), "cameras used", len({tuple(r["pic"]) for r in rows}))


def fix2(seed):
    """Classes from X (slots 2213..2221, two movement plans). One representative per class with at least 2 members gets 50 late patterns not used in arm A."""
    rng, ev, J = random.Random(seed), P.Eval(), jobs("X.jsonl")
    T = {k: r for k, r in table(ev, "X").items() if r.pic != BLACK}
    C = collections.defaultdict(list)
    for k, r in T.items():
        C[r.k].append(k)
    C = sorted((sorted(v) for v in C.values() if len(v) > 1), key=len, reverse=True)
    used = {tuple(j["late"]) for j in jobs("A_y.jsonl").values()}
    pats = [s for s in patterns(53, 62) if s not in used]
    pats = rng.sample(pats, 50)
    allp, cls = [], {}
    for v in C:
        rep = rng.choice(v)
        cls[rep] = v
        allp += [(c, rep, s) for c in v if c != rep for s in pats]
    pairs = rng.sample(allp, 100)
    need = sorted({(rep, s) for _, rep, s in pairs})
    put("B_y.jsonl", [dict(name=f"{rep}+{tag(s)}", late=s, tail=press(J[rep]["tail"], s)) for rep, s in need])
    put("B_pairs.jsonl", [dict(name=f"B{i:03d}", pic=["X", c], snd=["B_y", f"{rep}+{tag(s)}"], late=s, tail=press(J[c]["tail"], s)) for i, (c, rep, s) in enumerate(pairs)])
    print("classes", [len(v) for v in C], "pairs", len(pairs), "sounds to record", len(need), "cameras", len({p[0] for p in pairs}))


def predict(arm):
    ev, rows, cache = P.Eval(), [], {}
    for j in jobs(f"{arm}_pairs.jsonl").values():
        for d, k in (j["pic"], j["snd"]):
            f = D / d / f"{k}.pkl"
            if (d, k) not in cache:
                cache[d, k] = P.Rec(ev, f) if f.exists() else None
        a, b = cache[tuple(j["pic"])], cache[tuple(j["snd"])]
        ok = a and b and a.derail and b.derail and b.id >= 0
        w = ev.eval(b.id, a.fb) if ok else None
        rows.append(dict(name=j["name"], usable=bool(ok), end=b.end if ok else None, wr=w[0][:6] if ok else None, stop=w[1] if ok else None))
    put(f"{arm}_pred.jsonl", rows)
    print("predicted", sum(r["usable"] for r in rows), "of", len(rows))


def score(arm):
    ev, Q = P.Eval(), jobs(f"{arm}_pred.jsonl")
    n = collections.Counter()
    out = open(D / f"{arm}_score.txt", "w")
    for k, q in Q.items():
        f = D / f"{arm}_pairs" / f"{k}.pkl"
        n["pairs"] += 1
        if not f.exists():
            n["not played"] += 1
            continue
        r = P.Rec(ev, f)
        n["derail"] += r.derail
        if not r.derail or not q["usable"]:
            n["no derail or no prediction"] += 1
            print(k, "derail", r.derail, "usable", q["usable"], file=out)
            continue
        real, pred = [list(w) for w in r.rwr[:1]], q["wr"][:1]
        e, w = r.rend == q["end"], real == pred
        own = [list(x) for x in ev.eval(r.id, r.fb)[0][:1]] == real if r.id >= 0 else False
        vec = False
        if r.id >= 0 and r.rwr:                   # does the address hang on the vector registers (sound content)? test: change all lanes a little
            import ctypes as C
            r0, v0 = (C.c_uint32 * 32)(), (C.c_int16 * 256)()
            ev.d.pe_regs(r.id, r0, v0)
            for v in range(32):
                for l in range(8):
                    ev.d.pe_poke(r.id, 0, (v0[v * 8 + l] & 0xFFFF) ^ 0x0101, v, l)
            vec = [list(x) for x in ev.eval(r.id, r.fb)[0][:1]] != real
            for v in range(32):
                for l in range(8):
                    ev.d.pe_poke(r.id, 0, v0[v * 8 + l] & 0xFFFF, v, l)
        t = "none" if not real else "vector" if vec else "fixed"
        n["list end right"] += e
        n["first write right"] += w
        n["model right with its own picture and sound"] += own
        n[f"real {t}"] += 1
        n[f"real {t}: right"] += w
        n["end right, write wrong"] += e and not w
        print(k, "end", hex(r.rend or 0), hex(q["end"]), "real", [hex(x) for x in real[0]] if real else [], "pred", [hex(x) for x in pred[0]] if pred else [], "OK" if w else "WRONG", t, "own", own, file=out)
    s = json.dumps(n, indent=1)
    print(s, file=out)
    print(s)


if __name__ == "__main__":
    a = sys.argv[1]
    {"fix1": lambda: fix1(int(sys.argv[2])), "fix2": lambda: fix2(int(sys.argv[2])), "predict": lambda: predict(sys.argv[2]), "score": lambda: score(sys.argv[2])}[a]()
