"""N-06: sound class of a run = hidden state that a camera change alters. key = (time offset of the music, order of the note slots, DMA slots or not).
    python scripts/pair_class.py <run dir>      agreement of f(picture i, sound j) with the real run i, inside and outside a class"""
import collections
import pathlib
import pickle
import sys
from pair_model import start
from pair_notes import notes
import pair_lib as P


def key(ram, lst, dma=False):
    n = notes(ram)
    out = []
    for i in range(16):
        q = n.get(i)
        # sounds with a position (flag 1) keep only slot and sample position; their pan depends on the movement plan
        out.append(None if q is None else (q["smp"], round(q["freq"], 3 if q["fl"] & 1 else 5), q["pos"]) + ((q["dma"],) if dma else ()))
    return (lst[1], tuple(out))


if __name__ == "__main__":
    ev, L = P.Eval(), []
    for f in sorted(pathlib.Path(sys.argv[1]).glob("*.pkl")):
        rec = pickle.load(open(f, "rb"))
        if not rec["derail"]:
            continue
        r = P.Rec(ev, f)
        if r.id < 0 or r.pic == "14e764bc":
            continue
        ram, d, im, lst = start(rec)
        r.k1, r.k2 = key(ram, lst), key(ram, lst, True)
        L.append(r)
    T = collections.defaultdict(lambda: [0, 0, 0, 0])
    for a in L:
        for b in L:
            if a is b:
                continue
            c = "same snd hash" if a.snd == b.snd else "same class+dma" if a.k2 == b.k2 else "same class" if a.k1 == b.k1 else "other"
            w = ev.eval(b.id, a.fb)[0]
            ok = [x[:2] for x in w[:1]] == [x[:2] for x in a.rwr[:1]]
            t = T[c]
            t[0] += 1
            t[1] += ok
            t[2] += bool(a.rwr)
            t[3] += bool(a.rwr) and ok
    print("records", len(L), "pictures", len({r.pic for r in L}), "classes", len({r.k1 for r in L}), "with dma", len({r.k2 for r in L}), "sizes", [c for _, c in collections.Counter(r.k1 for r in L).most_common(12)])
    for c, t in T.items():
        print(f"{c}: ordered pairs {t[0]}, first write right {t[1]}; of those where the real run writes: {t[3]} of {t[2]}")
