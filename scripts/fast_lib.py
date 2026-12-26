"""S-01: shared search tools. Plays start from save states of an input-only run (L2, search only)."""
import ctypes as C
import hashlib
import json
import os
import time
import zlib
import pair_lib as P
from pair_gen import Gen, F, R
from pair_model import BOOT, FB1, FBN
import struct
import n64
from n64 import sym, A, B, Z
from mov_vc_try import aim
HEAD, T = F.BASE + F.SHIFT, sym("gGlobalTimer")
KEYBITS = 0xA0
GOOD = {"-4_2234_3752_12712_-2240000.0", "-4_2234_3752_12728_-2240000.0", "-4_2236_-8184_2792_-2970000.0", "-4_2236_8_5960_-3410000.0"}      # kinds of plan whose derails go on most often
# (states: runs/tmp/fast_ac.py; from power-on: runs/fast/survey)


class World:
    """Two cores in one process: `plain` draws nothing and is faster (moves Mario, records sounds), `m` draws real pictures (the last frames before the derail).
    A state of one loads into the other. The result of plain-then-real was the same as real only for runs/pair_hit_2.json (runs/tmp/fast_k.py)."""
    def __init__(self):
        real = n64.DLL
        n64.DLL = n64.ROOT / "external/n64headless/libn64.dll"
        self.g = Gen()
        self.plain = self.g.t.m
        n64.DLL = real
        self.m = n64.N64()
        self.n = 0

    def tail_state(self, tail, k, state=None):
        """Plain core: state when tail index k is the next poll."""
        p = self.plain
        p.load(state or self.g.s[0])
        p.movie(self.inputs(tail) + [R] * 400)
        for _ in range(600):
            if p.polls >= HEAD + k:
                break
            p.frame()
        return p.save()

    def branch(self, pl, kick):
        """pair_gen.Gen.branch, plus a state from before the second far move. -> (tail, state) or None"""
        g, r = self.g, F.R
        t, go = g.t, g.go
        self.early = self.plain.save()                      # about 24 polls before the end of the input
        go(r | A, *aim(t, pl["yaw1"]))
        go(r | A | B)
        for i in range(3):
            go(r, 0, -80 if i < pl["late"] - 5 else 0)
        mid = None
        for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 3, pl["yaw2"])):
            far, mid = g.q.pos, self.plain.save()
            for _ in range(n):
                q = go(r, *aim(t, yaw))
                if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                    break
            else:
                return None
        return [f"{v:08x}" for v in t.log[g.start:] + [R | (B << 16 if i == kick else 0) for i in range(8)]], mid

    def leg(self, pl, r0, cam, a, b):
        """Movie polls a+1 to b of pair_gen.Gen.prefix (long jumps on the spot), from the state that is loaded."""
        g = self.g
        g.cam = cam or {}
        js, early, signs = set(F.jumps(pl["p"])), set(pl["early"]), {int(k): v for k, v in pl["signs"].items()}
        for q in range(a + 1, b + 1):
            r = F.R if q >= r0 else 0
            if q in js:
                sg = signs.get(q, 0)
                g.go(Z | A | r, *(aim(g.t, F.s16f(F.YAW0 + (0 if sg > 0 else 0x8000))) if sg else (0, 0)))
            else:
                g.go(Z | r, 0, -80 if q in early else 0)

    def trunk(self, pl, cam, x):
        """Shared beginning up to movie poll x, R not yet held. -> state"""
        self.g.t.load(self.g.s)
        self.g.start = len(self.g.t.log)
        self.leg(pl, 9999, cam, F.BASE, x)
        return self.g.t.save()

    def twig(self, trunk, x, pl, r0, kick, cam):
        """The rest after trunk(). -> (tail, state near the end) or None"""
        try:
            self.g.t.load(trunk)
            self.leg(pl, r0, cam, x, pl["p"])
            for i in range(5):
                self.g.go(Z | F.R | A, 0, -80 if i < pl["late"] else 0)
            return self.branch(pl, kick)
        except RuntimeError:
            return None

    def make(self, pl, r0, kick, cam):
        """Whole input for one plan and camera. -> (tail, state near the end) or None"""
        try:
            self.g.prefix(pl, r0, cam)
            return self.branch(pl, kick)
        except RuntimeError:
            return None

    def sound(self, state, tail):
        """Plain core up to the frame with the first oversized DMA. -> (list end, snapshot of the frame start) or None. The picture is wrong here, the sound is not."""
        p, e = self.plain, self.inputs(tail)
        p.load(state)
        p.movie(e + [R] * 400)
        p.dma_log(True)
        self.n += 1
        for _ in range(200):
            if p.polls > len(e) + 6:
                break
            pre = None
            if p.polls > len(e) - 12:
                pre = (p.rdram(), p.rsp_mem(), p.read(p.u32(sym("gAudioTask")), 0x50))
            p.frame()
            for x in p.dma_log(True):
                if x[4]:
                    return (x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0), pre
        return None

    def inputs(self, tail):
        return self.g.e[:HEAD] + [int(v, 16) if isinstance(v, str) else v for v in tail]

    def play(self, state, tail, snap=False, cap=60, long=0):
        """Until the first oversized DMA of an audio task, then on: stops when the game stands still for 8 video frames, or alive after cap.
        -> dict(end, pic, fb, wr (writes of all derailed tasks outside the audio heap), odd (first oversized DMA per derailed task), save, changed, alive, snap) or None"""
        m = self.m
        self.n += 1
        if state:
            m.load(state)
        e = self.inputs(tail)
        m.movie(e + [R] * 4000)
        m.dma_log(True)
        save, first, fb, pre, bad, odd, wr = m.rdram(0x207700, 0x30), None, b"", None, {}, [], []
        last = since = None
        for _ in range(500 + long):
            if first is None and m.polls > len(e) - 10:
                fb = m.rdram(FB1, FBN)
                if snap:
                    task = m.u32(sym("gAudioTask"))
                    pre = (m.rdram(), m.rsp_mem(), m.read(task, 0x50))
            m.frame()
            for x in m.dma_log(True):
                if x[4] and x[7] not in bad:
                    bad[x[7]] = len(bad)
                    if first is None:
                        first, since, vi0 = (x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0), m.vi, m.vi
                        last = m.u32(T)
                    odd.append([x[1], x[2], x[3] + 8, x[4], m.vi - vi0])
                if x[0] and x[7] in bad and (not 0x1C1000 <= x[1] < 0x201000 or x[1] + ((x[3] + 8 + x[5]) * x[4]) + x[3] >= 0x207000) and len(wr) < 40:
                    wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
            if first is None:
                if m.polls > len(e) + 6:
                    return None
                continue
            t = m.u32(T)
            if t != last:
                last, since = t, m.vi
            still = m.vi - since
            if still >= max(8, long) or m.vi - vi0 >= cap + long:
                now = m.rdram(0x207700, 0x30)
                return dict(end=first, pic=hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8], fb=fb, wr=wr[:12], odd=odd[:6], tasks=len(bad), save=now.hex(),
                            changed=now != save, alive=still < 8, snap=pre)
        return None


class Eval:
    def one(self, i, fb):
        """Picture fb with sound state i as it is: (flags word, hit bytes) if the first task changes the save block without a spray, else None"""
        h, _ = self.scan([i], [fb], self.ev.info(i)[0], self.ev.info(i)[0], key=0, threads=1)
        return h[0] if h else None

    def __init__(self):
        P.DLL = "external/pair/fast_eval3.dll"
        self.ev = P.Eval()
        self.d = self.ev.d

    def add(self, snap):
        """RSP state of a derail (from play(snap=True)). -> (id, key without the list end) or (-1, None)"""
        ram, (d, im), ost = snap
        w = list(struct.unpack(">16I", ost[:64]))
        for i in (4, 6, 8, 10, 11, 12, 14):
            w[i] &= 0xFFFFFF if w[i] else 0
        i = self.ev.add(ram, d[:0xFC0] + struct.pack(">16I", *w), BOOT + im[len(BOOT):])
        if i < 0:
            return -1, None
        return i, self.key(i)

    def dump(self, i):
        b = C.create_string_buffer(self.d.fe_podsize())
        self.d.fe_dump(i, b)
        return zlib.compress(b.raw, 1)

    def load(self, z):
        return self.d.fe_load(zlib.decompress(z))

    def key(self, i):
        a, v = (C.c_uint32 * 32)(), (C.c_int16 * 256)()
        self.d.pe_regs(i, a, v)
        a, E = list(a), self.ev.info(i)[0]
        a[2] = a[2] - E & 0xFFFFFFFF
        a[28] = a[28] - E & 0xFFFFFFFF
        return hashlib.md5(json.dumps([a, list(v)]).encode()).hexdigest()[:10]

    def scan(self, ids, fbs, elo, ehi, key=KEYBITS, blocks=64, limit=30000, threads=3, most=4000):
        o, t = (C.c_uint32 * (17 * most))(), (C.c_uint64 * 3)()
        n = self.d.fe_ends((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), elo, ehi, key, blocks, limit, o, most, threads, t)
        return [tuple(o[17 * j:17 * j + 17]) for j in range(min(n, most))], list(t)


def P_first():
    """One recorded task as (ram, dmem, imem): the evaluator takes the rest of RDRAM from it."""
    import pickle
    from pair_model import start
    q = json.load(open(P.ROOT / "runs/pair/states.json"))[0]
    return start(pickle.load(open(P.ROOT / q["path"], "rb")))[:3]


def cells(ev, ids, fbs, ends, threads=1, key=KEYBITS, most=2000):
    """Offline key hits: 17 words per hit (state id, picture, list end, stop, blocks, save block)."""
    o = (C.c_uint32 * (17 * most))()
    n = ev.d.fe_cells((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), key, int(os.environ.get('FAST_BLOCKS', 64)), 30000, o, most, threads)
    return [tuple(o[17 * j:17 * j + 17]) for j in range(min(n, most))]


def joint():
    """Reachable sounds from fast_calib.py and the steering: {kind: (P(state), P(list end), variants)}; every variant counts the same."""
    import collections, glob, re
    S, E, N = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter()
    for p in glob.glob(str(P.ROOT / "runs/fast/joint/*.jsonl")):
        f = re.sub(r"\.\d+\.jsonl$", "", p.replace("\\", "/").split("/")[-1])
        for l in open(p):
            if l.endswith("\n"):
                s = [x for x in json.loads(l)["s"] if x[1] and x[0]]
                N[f] += bool(s)
                for e, k in s:
                    S[f][k] += 1 / len(s)
                    E[f][e] += 1 / len(s)
    return {f: ({k: v / N[f] for k, v in S[f].items()}, {k: v / N[f] for k, v in E[f].items()}, N[f]) for f in N if N[f]}


def buffers():
    """{state: set of audio buffers (0 = list ends near 0x1D1F00, 1 = near 0x1D5600) in which it was seen}. A state belongs to one buffer in nearly all cases."""
    import collections, glob
    B = collections.defaultdict(set)
    for p in glob.glob(str(P.ROOT / "runs/fast/joint/*.jsonl")):
        for l in open(p):
            if l.endswith("\n"):
                for e, k in json.loads(l)["s"]:
                    if e and k:
                        B[k].add(int(e > 0x1D4000))
    return B


def stars(words):
    """(flags word, stars) of file A from the 12 words at 0x207700."""
    b = struct.pack(">12I", *words) if not isinstance(words, bytes) else words
    fl = int.from_bytes(b[8:12], "big")
    return fl, sum(bin(b[12 + i] & 0x7F).count("1") for i in range(25)) + bin(fl >> 24 & 0x7F).count("1")
