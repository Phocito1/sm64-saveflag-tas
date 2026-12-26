"""S-08: can the picture be changed while the sound stays the same? SEARCH ONLY (L2). python scripts/xh_indep.py <seconds> <seed>
Base = plan + C buttons + late inputs. Changes that make no sound: another R poll, R let go and pressed again, C-left against C-right."""
import collections, json, random, sys, time
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, R
from xh_why import run
secs, seed = float(sys.argv[1]), int(sys.argv[2])
rng, w, E, P, t0 = random.Random(seed), H.World(), L.Eval(), H.plans(), time.time()
E.ev.add(*L.P_first())
f = open(D / f"indep.{H.TAG}.{seed}.jsonl", "a")
T = collections.defaultdict(collections.Counter)


def one(pl, r0, press, off=()):
    """off: polls >= r0 at which R is not held"""
    w.head()
    try:
        w.walk(pl, 9999, {q: press.get(q, 0) | (0x10 if q >= r0 and q not in off else 0) for q in range(HEAD, FAR + 1)}, HEAD + 1, FAR)
    except RuntimeError:
        return None
    t = w.g.t
    if abs(t.pos[2]) < 60e6 or w.plain.f32(w.plain.u32(H.MARIO + 0x88) + 0x54) > -79200:
        return None
    P3 = w.plain.read(H.sym("gLakituState") + 0x8C, 12).hex()
    w.plain.movie(w.inputs([f"{v:08x}" for v in t.log[HEAD:]] + ["00100000"] * 5) + [R] * 200)
    k, a, vi, pre, x = run(w)
    ram = pre[0]
    st = None
    if k == "std":
        i, st = E.add(pre)
        if i >= 0:
            H.keep(E, i, st)
            E.d.fe_drop(i)
    import struct, hashlib
    dp, dz = struct.unpack(">2I", pre[2][48:56])
    lst = ram[dp & 0xFFFFFF:(dp & 0xFFFFFF) + dz]
    return dict(kind=k, a=a, st=st, x=x, P=P3, size=dz, lst=hashlib.md5(lst).hexdigest()[:6])


while time.time() - t0 < secs:
    pl, r0 = rng.choice(P), rng.randint(2255, 2275)
    press = {**H.presses(rng, HEAD + 2, r0 - 1, rng.randint(0, 5), (0x4, 0x2, 0x1)), **H.presses(rng, r0, FAR - 2, rng.randint(0, 4), (4, 4, 8))}
    b = one(pl, r0, press)
    if not b:
        continue
    print("BASE", b["kind"], hex(b["a"]), b["st"], b["size"], b["lst"], "r0", r0, press, flush=True)
    for j in range(9):
        what = ("r0", "toggle", "swap")[j % 3]
        r1, off, p2 = r0, (), dict(press)
        if what == "r0":
            r1 = rng.randint(2252, 2290)
        elif what == "toggle":
            a = rng.randint(r0 + 2, 2285)
            off = set(range(a, a + rng.randint(1, 10)))
        else:
            p2 = {q: (3 - c if c in (1, 2) and rng.random() < .6 else c) for q, c in press.items()}
            if p2 == press:
                continue
        v = one(pl, r1, p2, off)
        if not v:
            T[what]["missed"] += 1
            continue
        same = "list" if v["lst"] == b["lst"] else "outcome" if (v["kind"], v["a"], v["st"]) == (b["kind"], b["a"], b["st"]) else "size" if v["size"] == b["size"] else "other"
        T[what][same] += 1
        T[what + " picture"][v["P"] == b["P"]] += 1
        print("   ", what, same, v["kind"], hex(v["a"]), v["st"], v["size"], v["lst"], "r0", r1, sorted(off)[:1], len(off), flush=True)
print("RESULT", {k: dict(v) for k, v in T.items()})

