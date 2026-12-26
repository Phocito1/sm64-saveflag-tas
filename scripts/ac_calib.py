"""S-09 step 2: which sounds (list end, RSP state) can late C-down patterns reach in the INTERPRETER build? SEARCH ONLY (states, L2).
    python scripts/ac_calib.py <seconds> <seed> [leaves per variant 10]
Variant = a stored movement of S-01 (runs/fast/pics.*, its own plan and camera). -> runs/ac/joint/<kind>.<seed>.jsonl {pic, s: [[end, state, pattern], ...]}, new states runs/ac/jstates/. Every sound is also tested with the variant's own picture."""
import collections, glob, json, random, sys, time, zlib
import ac_lib as A
from ac_lib import L, D
secs, seed, most = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 10
rng = random.Random(seed)
(D / "joint").mkdir(exist_ok=True); (D / "jstates").mkdir(exist_ok=True)
w, E, n = A.IW(), L.Eval(), collections.Counter()
E.ev.add(*L.P_first())
t0 = time.time()
ROWS = collections.defaultdict(list)
for g in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            q = json.loads(l)
            if q["fam"] in L.GOOD:
                ROWS[q["fam"]].append((g, l))
print("rows", {k: len(v) for k, v in ROWS.items()}, flush=True)


def picture(g, q):
    with open(g.replace(".jsonl", ".bin"), "rb") as b:
        b.seek(q["off"])
        return zlib.decompress(b.read(q["len"]))


fams = sorted(ROWS)
while time.time() - t0 < secs:
    g, l = rng.choice(ROWS[fams[n["variants"] % len(fams)]])
    q = json.loads(l)
    n["variants"] += 1
    fb, S, ln = picture(g, q), [], len(q["tail"])

    def leaf(pat, t, a):
        n["sounds"] += 1
        if not a or not a[0]:
            n["no derail"] += 1
            return
        i, k = E.add(a[1])
        if i < 0:
            return
        f = D / "jstates" / f"{k}.z"
        if not f.exists():
            f.write_bytes(E.dump(i))
            n["new states"] += 1
        S.append([a[0], k, pat])
        h = L.cells(E, [i], [fb], [a[0]], 1)
        E.d.fe_drop(i)
        if h:
            n["OWN HIT"] += 1
            print("OWN HIT", q["pic"], hex(a[0]), k, f"{h[0][7]:08x}", pat, g, flush=True)
            open(D / f"own.{seed}.jsonl", "a").write(json.dumps(dict(pic=q["pic"], end=a[0], st=k, flags=f"{h[0][7]:08x}", tail=[f"{v:08x}" for v in t])) + "\n")

    r = A.tree(w, q["tail"], ln - 17, ln - 8, leaf, most=most, rng=rng, keep=.75)
    if r is None:
        n["stopped"] += 1
    if S:
        open(D / "joint" / f"{q['fam']}.{seed}.jsonl", "a").write(json.dumps(dict(pic=q["pic"], early=q["plan"]["early"], late=q["plan"]["late"], s=S)) + "\n")
    if n["variants"] % 10 == 0:
        print(round(time.time() - t0), dict(n), flush=True)
print("RESULT", seed, dict(n), round(time.time() - t0), flush=True)

