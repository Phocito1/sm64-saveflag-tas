"""Search for a natural derail that writes into the tolerant pool of N-01. Input only, but tries start from a save state at movie poll 2190
(search only, L2); a hit has to be replayed from power-on (scripts/tol_verify.py) before it counts as L3.

    python scripts/tol_farm.py <out prefix> <seconds> <seed> [seed ...]        one process per seed, at most 4; appends, so it can be continued

Each round: a random far-left plan (search/mov_vc_farm.py) with a random poll from which R is held, which fixes the camera somewhere else and so
gives another picture. If the RSP derails, the picture is evaluated offline (scripts/tol/evald.cpp: 22 captured RSP states, every list end seen in natural
derails) for writes into the pool. Then variants with other buttons in the last polls move the list end: a few for every picture, many when the
offline model says that some reachable list end hits the pool. EVERY real derail is checked for pool writes in all of its tasks.
"""
import ctypes as C
import hashlib
import json
import pathlib
import random
import subprocess
import sys
import time
import zlib

R, FB1, LO, HI = 0x00100000, 0x3B5000, 0x1D1CC0, 0x1D23A0
STRIP = (640 * 158, 640 * 196)
# start addresses of a 0x20-byte write that gives progress in the forced tests (research/N-01, runs/tol/fine_vcutm.jsonl)
POOL = [(0x32D588, 0x32D588), (0x2076F0, 0x207728), (0x32DDD8, 0x32DDD8), (0x33B250, 0x33B250)]


def worker(prefix, seconds, seed):
    import rsp_vk  # noqa: F401
    root = pathlib.Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "search"))
    import m64lib
    import mov_vc_farm as F
    from mov_vc_try import aim
    from n64 import A, B, CD, CL, CR, CU, Z, sym
    from tas import Tas
    ev = C.CDLL(str(root / "external/tol/evald.dll"))
    nt = ev.tol_load(str(root / "runs/tol/tasks.bin").encode())
    pool = (C.c_uint32 * (2 * len(POOL)))(*[v for p in POOL for v in p])

    def offline(strip):
        out, tally = (C.c_uint32 * (8 * 64))(), (C.c_uint32 * 4)()
        n = ev.tol_eval(strip, LO, HI, pool, len(POOL), out, 64, tally)
        return [tuple(out[8 * i:8 * i + 8]) for i in range(n)], list(tally)

    class Farm(F.Farm):
        def __init__(self):
            e = m64lib.headset()
            self.t, self.e, self.pans = Tas(), e, []
            for v in e[:F.BASE + F.SHIFT]:
                self.t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
            self.s = self.t.save()

        def play(self, pl, kick_at, r0):
            """As in mov_vc_farm, but R is held from poll r0 on."""
            t = self.t
            t.load(self.s)
            js, start, p = F.jumps(pl["p"]), len(t.log), pl["p"]
            go = lambda b, x=0, y=0: self.step(b, x, y, False)
            for q in range(F.BASE + 1, p + 1):
                r = F.R if q >= r0 else 0
                if q in js:
                    sg = pl["signs"].get(q, 0)
                    go(Z | A | r, *(aim(t, F.s16f(F.YAW0 + (0 if sg > 0 else 0x8000))) if sg else (0, 0)))
                else:
                    go(Z | r, 0, -80 if q in pl["early"] else 0)
            for i in range(5):
                go(Z | F.R | A, 0, -80 if i < pl["late"] else 0)
            go(F.R | A, *aim(t, pl["yaw1"]))
            go(F.R | A | B)
            for i in range(3):
                go(F.R, 0, -80 if i < pl["late"] - 5 else 0)
            for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 3, pl["yaw2"])):
                far = self.q.pos
                for _ in range(n):
                    q = go(F.R, *aim(t, yaw))
                    if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                        break
                else:
                    return None
            tail = t.log[start:]
            return tail + [R | (B << 16 if i == kick_at else 0) for i in range(8)]

    farm = Farm()
    m, rng, f = farm.t.m, random.Random(seed), open(f"{prefix}.{seed}.jsonl", "a")
    head, T = farm.e[:F.BASE + F.SHIFT], sym("gGlobalTimer")
    seen, n = set(), dict(plans=0, missed=0, noderail=0, derails=0, pictures=0, offhits=0, variants=0, vderails=0, poolhits=0, matchE=0, evals=0, inrange=0)

    def run(state, entries, grab, watch):
        """Play from a state. Returns (first record, writes of all bad tasks, picture strip, alive)."""
        m.load(state)
        m.movie(entries + [R] * 2000)
        m.dma_log(True)
        first, strip, wr, frozen, last, v, bad = None, b"", [], 0, -1, 0, set()
        while True:
            pre = m.rdram(FB1 + STRIP[0], STRIP[1] - STRIP[0]) if grab and first is None and m.polls > len(entries) - 14 else b""
            m.frame()
            v += 1
            for w, dram, sp, ln, cnt, skip, pc, task in m.dma_log(True):
                if cnt:
                    bad.add(task)
                    if first is None:
                        first, strip = dict(v=v, poll=m.polls, vi=m.vi, end=dram if cnt == 255 and sp == 0x380 else 0), pre
                if w and task in bad and cnt == 0:
                    wr.append((dram, ln + 8, len(bad)))
            t = m.u32(T)
            frozen, last = (frozen + 1 if t == last else 0), t
            if frozen > 14 or first is None and m.polls > len(entries) + 8 or first and v > first["v"] + watch:
                return first, wr, strip, frozen < 5

    def check(first, wr, entries, tag, extra=None):
        """Count and save pool hits of a real derail."""
        n["inrange"] += any(0x25C00 <= a < 0x38F800 and not 0x1C1000 <= a < 0x201000 and k == 1 for a, _, k in wr)
        real.append([first["end"], first["vi"], sorted({(a, l, k) for a, l, k in wr if not 0x1C1000 <= a < 0x201000})])
        hit = [(hex(a), l, k) for a, l, k in wr if any(lo <= a <= hi for lo, hi in POOL)]
        if hit:
            n["poolhits"] += 1
            f.write(json.dumps(dict(HIT=hit, tag=tag, first=first, tail=[f"{q:08x}" for q in entries[len(head):]], extra=extra)) + "\n")
            f.flush()
            print("POOL HIT", hit, tag, flush=True)
        return hit

    real, sentinel, tm = [], None, dict(plan=0, play=0, base=0, off=0, var=0)
    real, sentinel, tm = [], None, dict(plan=0.0, play=0.0, base=0.0, off=0.0, var=0.0)

    def lap(k):
        tm[k] += time.time() - tm.get('t', time.time())
        tm['t'] = time.time()
    t0 = time.time()
    lap('plan')
    while time.time() - t0 < seconds:
        p = rng.choice((2228, 2230, 2232, 2234, 2236))
        found = list(F.plans(rng, p))
        rng.shuffle(found)
        lap('plan')
        for pl in found[:3]:
            n["plans"] += 1
            r0 = rng.choice((2222, *range(2193, 2226)))
            try:
                tail = farm.play(pl, rng.choice((0, 0, 1, 2)) if pl["xs"][1] <= -79900 else 1, r0)
            except RuntimeError:
                continue
            if tail is None:
                n["missed"] += 1
                continue
            lap('play')
            e = head + tail
            first, wr, strip, ok = run(farm.s[0], e, True, 6)
            if first is None:
                n["noderail"] += 1
                continue
            n["derails"] += 1
            check(first, wr, e, "base")
            h = hashlib.md5(strip).hexdigest()
            new = h not in seen and len(strip) == STRIP[1] - STRIP[0]
            seen.add(h)
            lap('base')
            if sentinel is None:
                sentinel = (e, h)
            elif n['derails'] % 25 == 0:  # the RDP model can stop drawing for good after a bad command list
                h2 = hashlib.md5(run(farm.s[0], sentinel[0], True, 1)[2]).hexdigest()
                n['sentinels'] = n.get('sentinels', 0) + 1
                if h2 != sentinel[1]:
                    print('SENTINEL FAILED', n, flush=True)
                    break
            hits = []
            if new:
                n["pictures"] += 1
                hits, tally = offline(strip)
                n["evals"] += tally[0]
                n["offhits"] += bool(hits)
                f.write(json.dumps(dict(pic=h, r0=r0, p=p, first=first, tally=tally, hits=[[q[0], *map(hex, q[1:])] for q in hits],
                                        strip=zlib.compress(strip, 9).hex(), tail=[f"{q:08x}" for q in tail])) + "\n")
                f.flush()
            lap('off')
            # variants: other buttons in the last polls
            want = {q[1] for q in hits}
            d = first["poll"]
            m.load(farm.s[0])
            m.movie(e + [R] * 100)
            while m.polls < d - 6:
                m.frame()
            st, ends = m.save(), {}
            for i in range(200 if hits else 3):
                v = list(e)
                for q in range(d - 6, min(len(v), d + 1)):
                    if rng.random() < .35:
                        v[q] ^= rng.choice((A, B, Z, CU, CD, CL, CR, CL | CR, A | B)) << 16
                a, wr, strip2, ok = run(st, v, False, 5)
                n["variants"] += 1
                if a is None:
                    continue
                n["vderails"] += 1
                ends[a["end"]] = ends.get(a["end"], 0) + 1
                n["matchE"] += a["end"] in want
                check(a, wr, v, "variant", dict(want=[hex(q) for q in want]))
            if hits:
                f.write(json.dumps(dict(cand=h, want={hex(q): sorted({x[0] for x in hits if x[1] == q}) for q in want}, ends={hex(k): c for k, c in sorted(ends.items())})) + "\n")
                f.flush()
            lap('var')
            f.write(json.dumps(dict(real=real)) + "\n")
            real.clear()
            if n["derails"] % 20 == 0:
                print(round(time.time() - t0), n, {k: round(q) for k, q in tm.items() if k != 't'}, flush=True)
            if time.time() - t0 > seconds:
                break
    f.write(json.dumps(dict(total=n, seconds=seconds, seed=seed, states=nt)) + "\n")
    print("RESULT", seed, n, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], sys.argv[2], s], stdout=open(f"{sys.argv[1]}.{s}.log", "a"),
                               stderr=subprocess.STDOUT) for s in sys.argv[3:7]]
        for p in ps:
            p.wait()
