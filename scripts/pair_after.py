"""N-06 step 5c: the first derailed task writes the flags, a LATER derailed task hangs the RSP. Look for inputs in the last polls that keep the write and let the
game go on. SEARCH ONLY (save states, L2).
    python scripts/pair_after.py <out prefix> <seconds> <hit json> <seed> [seed ..]
Changes 1 to 5 polls (buttons, sometimes the stick) from 5 polls before to 12 polls after the first odd DMA. 'timer' = game frames in 120 video frames."""
import collections
import json
import random
import subprocess
import sys
import time


def worker(prefix, seconds, src, seed):
    from pair_gen import Gen, F, R
    from n64 import sym
    base = [int(v, 16) for v in json.load(open(src))["tail"]]
    g, rng, f, t0, n, HEAD = Gen(), random.Random(seed), open(f"{prefix}.{seed}.jsonl", "a"), time.time(), collections.Counter(), F.BASE + F.SHIFT
    m, T, seen, second = g.t.m, sym("gGlobalTimer"), set(), collections.Counter()
    from n64 import A, B, Z, CL, CR
    CD, CU, START = 0x0004, 0x0008, 0x1000
    full = g.e[:HEAD] + base
    base16 = base + [R] * 40

    def run(state, tail):
        m.load(state)
        m.movie(g.e[:HEAD] + tail + [R] * 400)
        m.dma_log(True)
        first, bad, wr, t = None, {}, [], 0
        for _ in range(200 if state is g.s[0] else 40):
            m.frame()
            for x in m.dma_log(True):
                if x[4] and x[7] not in bad:
                    bad[x[7]] = len(bad)
                    if first is None:
                        first = (x[1], m.polls)
                if x[0] and x[7] in bad and len(wr) < 60:
                    wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
            if first and not t:
                t = m.vi + 24
                timer = m.u32(T)
            if t and m.vi >= t:
                break
        if not first:
            return None
        alive = m.u32(T) - timer
        if alive > 8:
            for _ in range(120):
                m.frame()
            alive = m.u32(T) - timer
        return first, wr, m.u32(0x80207708), alive, len(bad)

    m.load(g.s[0])
    m.movie(full + [R] * 400)
    b = run(g.s[0], base)
    print("base", b and (hex(b[0][0]), b[0][1], b[1][:4], f"{b[2]:08x}", b[3], b[4]), flush=True)
    p1 = b[0][1] - HEAD                                       # tail index of the poll count at the first odd DMA
    m.load(g.s[0])
    m.movie(full + [R] * 400)
    while m.polls < HEAD + p1 - 7:
        m.frame()
    st = m.save()
    while time.time() - t0 < seconds:
        t = list(base16)
        for _ in range(rng.randint(1, 5)):
            i = rng.randint(p1 - 5, p1 + 12)
            t[i] = rng.choice((t[i] ^ rng.choice((A, B, Z, CL, CR, CD, CU, START)) << 16, t[i] ^ rng.choice((A, B, Z, CL, CR, CD, CU, START)) << 16, t[i] & ~R, t[i] & ~0xFFFF | rng.choice((0x5000, 0xB000, 0x0050, 0x00B0))))
        if tuple(t) in seen:
            continue
        seen.add(tuple(t))
        n["runs"] += 1
        r = run(st, t)
        if not r:
            n["no derail"] += 1
            continue
        hit = any(x[2] == 0 and 0x2076D8 <= x[0] < 0x207730 for x in r[1])
        n["derails"] += 1
        n["write kept"] += hit
        second[str([x for x in r[1] if x[3]][:2]), r[4]] += hit
        if hit and r[3] > 8:
            n["goes on"] += 1
            n["goes on, key bit"] += bool(r[2] & 0xF0)
            f.write(json.dumps(dict(HIT=[x for x in r[1]][:8], flags=f"{r[2]:08x}", timer=r[3], tasks=r[4], tail=[f"{v:08x}" for v in t])) + "\n")
            f.flush()
            print("GOES ON", f"{r[2]:08x}", "timer +", r[3], "derailed tasks", r[4], r[1][:3], flush=True)
        if n["runs"] % 100 == 0:
            print(round(time.time() - t0), dict(n), "later outcomes", len(second), second.most_common(4), flush=True)
    print("RESULT", seed, dict(n), "later outcomes", len(second), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], float(sys.argv[3]), sys.argv[4], int(sys.argv[5]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", *sys.argv[1:4], s], stdout=open(f"{sys.argv[1]}.{s}.log", "a"), stderr=subprocess.STDOUT) for s in sys.argv[4:10]]
        for p in ps:
            p.wait()
