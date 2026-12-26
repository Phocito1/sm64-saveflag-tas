"""S-06: shared parts of the hit search on the short setup (runs/su/prefix_best.json). Plays start from save states of an input-only run (L2, search only).
Everything is kept in runs/sh. Copies of ideas from scripts/fast_farm2.py, fast_calib.py, fast_scan.py (S-01)."""
import collections
import glob
import hashlib
import json
import pickle
import re
import zlib
import su_patch2 as SP
import fast_lib as L
from su_world import World2
from fast_plans import index
from n64 import CL, CR, CD, CU
D = L.P.ROOT / "runs/sh"
BASE, SHIFT, HEAD, R, KEYBITS = L.F.BASE, L.F.SHIFT, L.HEAD, L.R, L.KEYBITS
ROW0, ROW1 = 186, 206                                       # picture lines that list ends near 0x1D5400 reach


def pic(fb):
    return hashlib.md5(fb[640 * ROW0:640 * ROW1]).hexdigest()[:8]


class World(World2):
    def __init__(self, head="head.z"):
        """head: state at the end of the head whose plays agree best with power-on (scripts/sh_phase.py)."""
        super().__init__()
        if (D / head).exists():
            self.g.s = (pickle.loads(zlib.decompress((D / head).read_bytes())), self.g.s[1])

    def play(self, *a, **k):
        r = super().play(*a, **k)
        if r:
            r["pic"] = pic(r["fb"])
        return r


def kind(q):
    return "_".join(map(str, (q["bad"] + SHIFT, index(q["xs"][q["i"]]), q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))


def pool(*files):
    K = collections.defaultdict(list)
    for f in files or ("runs/su/clean2_class2.jsonl",):
        for l in open(L.P.ROOT / f):
            for q in json.loads(l)["plans"]:
                if q["base"] == SP.B.get("name", q["base"]):
                    q["signs"] = {int(k): v for k, v in q["signs"].items()}
                    K[kind(q)].append(q)
    return K


def keep(E, i, k):
    p = D / "jstates" / f"{k}.z"
    if not p.exists():
        p.write_bytes(E.dump(i))


def joint(merge=True):
    """{kind: (P(state), P(list end), variants)}; every variant counts the same."""
    S, X, N = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter()
    for p in glob.glob(str(D / "joint/*.jsonl")):
        f = re.sub(r"\.\d+\.jsonl$", "", p.replace("\\", "/").split("/")[-1])
        for l in open(p):
            if l.endswith("\n"):
                s = [x for x in json.loads(l)["s"] if x[1] and x[0]]
                N[f] += bool(s)
                for e, k in s:
                    S[f][k] += 1 / len(s)
                    X[f][e] += 1 / len(s)
    return {f: ({k: v / N[f] for k, v in S[f].items()}, {k: v / N[f] for k, v in X[f].items()}, N[f]) for f in N if N[f]}


def cams(rng, a, b, p=1.0):
    """Random C-left / C-right polls in a..b-1"""
    c, q = {}, a + rng.randint(0, 6)
    while q < b:
        if rng.random() < p:
            c[q] = rng.choice((CL, CR))
        q += rng.randint(2, 9)
    return c
