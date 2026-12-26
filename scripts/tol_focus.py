"""Focused search for N-01: one natural picture for which the offline model gives a write to the save flags (0x80207708) at one list end. Keep the
picture, change only buttons during the last polls, so that other sounds move the list end and the RSP's sound state. Input only, but tries start from save
states of the same input (search only, L2); a hit must be replayed from power-on (scripts/tol_verify.py) before it counts as L3.

    python scripts/tol_focus.py <out prefix> <picture md5 prefix> <list end hex> <seconds> <seed> [seed ...]      one process per seed, at most 3; appends
"""
import collections
import glob
import json
import pathlib
import random
import subprocess
import sys
import time
import zlib

FB1, STRIP = 0x3B5000, (640 * 158, 640 * 196)
KEYS = (0x2076F0, 0x207708)
C_ONLY = [0x0008, 0x0004, 0x0002, 0x0001, 0x000A, 0x0006, 0x0003, 0x0009]


def plan(root, md5):
    for g in sorted(glob.glob(str(root / "runs/tol/farm.*.jsonl"))):
        for l in open(g):
            if md5 in l[:60]:
                r = json.loads(l)
                if r.get("pic", "").startswith(md5):
                    return r
    raise SystemExit("picture not found")


def worker(prefix, md5, end, seconds, seed):
    import rsp_vk  # noqa: F401
    root = pathlib.Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "search"))
    import m64lib
    import mov_vc_farm as F
    from n64 import A, B, Z, N64, sym
    rec, T = plan(root, md5), sym("gGlobalTimer")
    ref = zlib.decompress(bytes.fromhex(rec["strip"]))
    o = end + 0x1FD808 - (FB1 + STRIP[0])
    ref_row = ref[o:o + 0x1000]
    e = m64lib.headset()[:F.BASE + F.SHIFT] + [int(q, 16) for q in rec["tail"]]
    d, m, rng, f = rec["first"]["poll"], N64(), random.Random(seed), open(f"{prefix}.{seed}.jsonl", "a")
    m.movie(e + [0x00100000] * 2000)
    st = {}
    for w in (60, 40, 24, 12, 6):
        while m.polls < d - w:
            m.frame()
        st[w] = m.save()
    n, ends = collections.Counter(), collections.Counter()

    def go(w, v):
        m.load(st[w])
        m.movie(v + [0x00100000] * 2000)
        m.dma_log(True)
        first, row, bad, wr, t = None, b"", set(), [], 0
        for _ in range(300):                               # limit: the game can stop reading the controller
            pre = m.rdram(FB1 + STRIP[0], len(ref)) if first is None and m.polls > d - 4 else b""
            m.frame()
            t += 1
            for wri, dram, sp, ln, cnt, skip, pc, task in m.dma_log(True):
                if cnt:
                    bad.add(task)
                    if first is None:
                        first, row = dram if cnt == 255 and sp == 0x380 else 0, pre
                        t = 0
                if wri and task in bad and cnt == 0:
                    wr.append((dram, ln + 8, len(bad)))
            if first is None and m.polls > d + 12 or first is not None and t > 4:
                return first, row, [x for x in wr if not 0x1C1000 <= x[0] < 0x201000]
        n["stuck"] += 1
        return None, b"", []

    first, strip, wr = go(6, e)
    print("reference", hex(first or 0), "expected", hex(rec["first"]["end"]), "same picture", strip == ref, wr, flush=True)
    t0 = time.time()
    while time.time() - t0 < seconds:
        w, v = rng.choice((60, 40, 24, 24, 12, 12, 6)), list(e)
        dens = rng.choice((.05, .15, .35))
        full = rng.random() < .3                       # also A, B, Z in the last polls
        for q in range(d - w, min(len(v), d + 1)):
            if rng.random() < dens:
                v[q] ^= (rng.choice((A, B, Z, A | B)) if full and q >= d - 6 else rng.choice(C_ONLY)) << 16
        first, strip, wr = go(w, v)
        n["tries"] += 1
        if first is None:
            continue
        n["derails"] += 1
        ends[first] += 1
        same = strip[o:o + 0x1000] == ref_row
        n["same row"] += same
        n["end"] += first == end
        n["end and same row"] += first == end and same
        near = [x for x in wr if 0x200000 <= x[0] < 0x210000]
        hit = [x for x in wr if KEYS[0] <= x[0] <= KEYS[1] and x[1] == 0x20]
        if first == end or near or hit:
            n["near"] += bool(near)
            f.write(json.dumps(dict(end=hex(first), same=same, w=w, wr=[(hex(a), l, k) for a, l, k in wr], hit=bool(hit), flags=m.rdram(0x207708, 4).hex(),
                                    tail=[f"{q:08x}" for q in v[F.BASE + F.SHIFT:]])) + "\n")
            f.flush()
        if hit:
            n["HITS"] += 1
            last, still = -1, 0
            for i in range(600):
                m.frame()
                t = m.u32(T)
                still, last = (still + 1 if t == last else 0), t
                if still > 60:
                    break
            print("KEY HIT", hit, "flags", m.rdram(0x207708, 4).hex(), "alive after 600 VIs" if still <= 60 else f"game stops after {i} VIs", flush=True)
            f.write(json.dumps(dict(HIT=hit, alive=still <= 60, stop=i, tail=[f"{q:08x}" for q in v[F.BASE + F.SHIFT:]])) + "\n")
            f.flush()
        if n["tries"] % 50 == 0:
            print(round(time.time() - t0), dict(n), flush=True)
    f.write(json.dumps(dict(total=dict(n), seconds=seconds, seed=seed, ends={hex(k): c for k, c in ends.most_common()})) + "\n")
    print("RESULT", seed, dict(n), {hex(k): c for k, c in ends.most_common(30)}, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3], int(sys.argv[4], 16), float(sys.argv[5]), int(sys.argv[6]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", *sys.argv[1:5], s], stdout=open(f"{sys.argv[1]}.{s}.log", "a"), stderr=subprocess.STDOUT)
              for s in sys.argv[5:8]]
        for p in ps:
            p.wait()
