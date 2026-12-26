"""S-08: shared parts of the hit search on the S-07 setup (derail VI 4994, Castle Grounds VI 5038). Plays start from save states of an input-only run (L2, search only).
Environment XH_HEAD = 0..4 (runs/xh/head_<n>.json, made by xh_heads.py). Built on su_patch2 / fast_lib (S-05, S-01); everything is kept in runs/xh."""
import glob, hashlib, json, os, pathlib, random, sys
TAG = os.environ.get("XH_HEAD", "1")
os.environ["SU_BASE"] = f"runs/xh/head_{TAG}.json"
os.environ.setdefault("FAST_BLOCKS", "500")
import su_patch2 as SP
import fast_lib as L
from su_world import World2
from su_blj import s16
from mov_vc_try import aim
from n64 import A, B, Z, CL, CR, CD, CU, sym
from tas import MARIO
D = L.P.ROOT / "runs/xh"
HEAD, FAR, R, RB = L.HEAD, 2302, L.R, 0x10
ROW0, ROW1, LOOK = 184, 208, (188, 200)                      # kept lines; lines that count for the name of a picture (list ends 0x1D4E00 to 0x1D5500 read lines 188 to 199)
CC = (CU, CD, CL, CR)


def pic(fb):
    return hashlib.md5(fb[640 * LOOK[0]:640 * LOOK[1]]).hexdigest()[:8]


def plans(tag=TAG):
    return [json.loads(l) for l in open(D / f"plans_{tag}.jsonl")]


class World(World2):
    def __init__(self):
        super().__init__()
        self.g.start = HEAD

    def stick(self, pl):
        """{poll: +1/-1} for the first long jumps, set of polls with the stick back"""
        return {HEAD + 1 + 2 * i: g for i, g in enumerate(pl["signs"])}, set(pl["dec"])

    def walk(self, pl, r0, press, a, b):
        """Polls a..b from the state that is loaded."""
        t = self.g.t
        sg, dec = self.stick(pl)
        for w in range(a, b + 1):
            k = Z | (RB if w >= r0 else 0) | press.get(w, 0)
            if w in sg:
                t.step(k | A, *(aim(t, s16(SP.B["yaw0"] + (0 if sg[w] > 0 else 0x8000))) if sg[w] else (0, 0)))
            else:
                t.step(k, 0, -80 if w in dec else 0)

    def head(self):
        self.g.t.load(self.g.s)

    def tail(self, pl, r0, press, a, after=()):
        """Play polls a..FAR (state is at a - 1). -> tail or None if the far step or the far pan is missing"""
        try:
            self.walk(pl, r0, press, a, FAR)
        except RuntimeError:
            return None
        m, t = self.plain, self.g.t
        mo = m.u32(MARIO + 0x88)
        if abs(t.pos[2]) < 60e6 or m.f32(mo + 0x54) > -79200:
            return None
        return [f"{v:08x}" for v in t.log[HEAD:]] + [f"{R | b << 16:08x}" for b in (list(after) + [0] * 5)[:5]]

    def play(self, *a, **k):
        r = super().play(*a, **k)
        if r:
            r["pic"] = pic(r["fb"])
        return r


def presses(rng, a, b, n, kinds=CC):
    """n random C buttons in polls a..b, never two polls in a row"""
    p = {}
    for _ in range(n):
        q = rng.randint(a, b)
        if q - 1 not in p and q + 1 not in p:
            p[q] = rng.choice(kinds)
    return p


def pulses(rng, p, a, b, n):
    """Adds n short R holds (bit 0x10) in polls a..b to the button pattern p: the camera stops, then flies on, and gets to places beside its usual way. New variety, checked with xh_vwalk.py <seed> <count> pulse"""
    for _ in range(n):
        q = rng.randint(a, b)
        for i in range(q, min(b, q + rng.choice((1, 2, 3, 4, 6, 8))) + 1):
            p[i] = p.get(i, 0) | RB
    return p


def keep(E, i, k):
    p = D / "jstates" / f"{k}.z"
    if not p.exists():
        p.write_bytes(E.dump(i))


def good(tag=TAG):
    """Exit plans that worked in the emulator (xh_good.py)"""
    r = []
    for g in glob.glob(str(D / f"good_{tag}.*.jsonl")):
        r += [j for j in map(json.loads, open(g)) if j["ok"]]
    return r


def sounds():
    """All recorded derails of the normal kind: [(list end, state)]"""
    r = []
    for g in glob.glob(str(D / "why.*.jsonl")) + glob.glob(str(D / "joint/*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                for a, s in [x[:2] for x in j["s"]] if "s" in j else [(j["a"], j["st"])] if j["kind"] == "std" else []:
                    if s and 0x1D4C00 <= a <= 0x1D5600:
                        r.append((a, s))
    return r


def ends():
    """[(list end, probability)] smoothed over +-2 steps, the likely 97 %"""
    import collections
    c = collections.Counter()
    v = sounds()
    for a, _ in v:
        for d, p in ((-16, .1), (-8, .2), (0, .4), (8, .2), (16, .1)):
            c[a + d] += p / len(v)
    return sorted((a, p) for a, p in c.items())


def states(E):
    """Recorded RSP states with a normal list end: [(name, id in E, list end)]"""
    r, had = [], set()
    for a, k in sounds():
        if k not in had and (D / "jstates" / f"{k}.z").exists():
            had.add(k)
            i = E.load((D / "jstates" / f"{k}.z").read_bytes())
            if 0x1D4C00 <= E.ev.info(i)[0] <= 0x1D5600:
                r.append((k, i, E.ev.info(i)[0]))
    return r


class Exit(World):
    """World with the speed planner of xh_plan.py"""
    def __init__(self):
        super().__init__()
        from xh_plan import Plan
        self.p = Plan(L.P.ROOT, SP.B, plans())
        self.gcam = sym("gCamera")

    def go(self, q, keys, d=0, back=False):
        """One poll q: jump polls press A, others may hold the stick back."""
        t, k = self.g.t, Z | keys
        if q <= 2300 and (q - HEAD) % 2:
            t.step(k | A, *self.p.stick(t.m.s16(t.m.u32(self.gcam) + 2), d))
        else:
            t.step(k, 0, -80 if back else 0)

    def trunk(self, r0, press, rng, upto, n=None):
        """From the head to poll `upto`: random stick in the first 8 jumps, then one tuned jump; n landing polls with the stick back. press = {poll: C button}. -> plan dict (state is left at upto) or None"""
        t, q1 = self.g.t, 2256
        self.head()
        sg, k = self.p.coarse(rng, n)
        for q in range(HEAD + 1, q1):
            self.go(q, (RB if q >= r0 else 0) | press.get(q, 0), sg.get(q, 0))
        q = q1 - 1
        x = self.p.tune(t.speed, q, q1, k, rng)
        if not x:
            return None
        d, dec = x
        while q < upto:
            q += 1
            self.go(q, (RB if q >= r0 else 0) | press.get(q, 0), d if q == q1 else 0, q in dec)
        return dict(dec=dec, r0=r0, press={str(a): b for a, b in press.items()}, upto=upto)

    def finish(self, dec, press, q, r0=0, after=()):
        """Polls q+1 .. FAR. -> tail or None"""
        t = self.g.t
        for a in range(q + 1, FAR + 1):
            self.go(a, (RB if a >= r0 else 0) | press.get(a, 0), 0, a in dec)
        mo = self.plain.u32(MARIO + 0x88)
        if abs(t.pos[2]) < 60e6 or self.plain.f32(mo + 0x54) > -79200:
            return None
        return [f"{v:08x}" for v in t.log[HEAD:]] + [f"{R | b << 16:08x}" for b in (list(after) + [0] * 5)[:5]]


def worth(h):
    """h = [list end, flags, stars, ..]. Only drained moat (0x200) with under 50 stars can beat v3: a full moat costs about 412 VI more (runs/rs/route_xh1.txt), 50 stars or more about 490 to 590 VI (S-02)."""
    return 1 if int(h[1], 16) & 0x200 and h[2] < 50 else .02


def value(j, c):
    """How much is it worth to steer this place?"""
    if c["bad"] >= 4 and not c["hits"]:
        return 0
    return sum(h[4] * h[5] * worth(h) for h in j["hits"]) / (1 + c["sounds"] * j["pot"] * .12 + (c["hits"] / 3) ** 2)
