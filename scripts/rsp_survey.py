"""RESEARCH ONLY (no derail is forced; the RSP result is simulated). How often do real pictures lead the silent derail to a write?

Plays random but seeded input in Castle Grounds with real pictures. After every game frame it takes RDRAM and works out
what the RSP would do if a silent derail ran the current audio command list to its end.
    python scripts/rsp_survey.py <out.json> <game_frames> <seed> [seed ...]     (one process per seed, at most 6)
"""
import collections
import json
import random
import subprocess
import sys


def moves(seed):
    """Seeded input: hold one stick direction and camera choice for 10 to 40 frames."""
    from n64 import A, B, Z, CU, CD, CL, CR, R
    rnd = random.Random(seed)
    while True:
        a, b = rnd.choice([(0, 80), (80, 0), (-80, 0), (0, -80), (60, 60), (-60, 60), (60, -60), (-60, -60), (0, 0)])
        btn = rnd.choice([0, 0, A, B, Z, CL, CR, CU, CD, R, A | Z])
        for i in range(rnd.randint(10, 40)):
            yield (btn if i % 12 < 4 else 0), a, b


def worker(frames, seed):
    import rsp_vk  # noqa: F401
    from rsp_lib import Case, RUNS
    from rsp_sim import load_snap, silent
    m = Case(str(RUNS / "castle_headset.json"), 5).m
    snap = load_snap(RUNS / "rsp_silent_regs.json")
    mv, ends, hits, stops, wr = moves(seed), {}, [], collections.Counter(), collections.Counter()
    last = m.polls
    inputs = []
    m.dma_log(True)
    for f in range(frames):
        b, a, c = next(mv)
        inputs.append((b, a, c))
        m.pad(b, a, c)
        while m.polls == last:
            m.frame()
        last = m.polls
        cur = {}
        for e in m.dma_log(True):
            if not e[0] and e[2] == 0x380 and 0x1CE000 <= e[1] < 0x1D8000:
                cur[e[7]] = (e[1] + e[3] + 8)
        for t, end in cur.items():
            ends[end < 0x1D3700] = end
        ram = m.rdram()
        for end in ends.values():
            s, why = silent(ram, end, snap)
            first = next((d for d in s.dma[1:] if d[0] != "RDP"), None)
            key = why[0] if why[0] != "VEC" else f"VEC {why[1]:03x}"
            tgt = (s.d[0], )
            stops[key] += 1
            nw = [w for w in s.writes]
            ok = [w for w in nw if w[0] < 0x400000]
            wr["any"] += bool(nw)
            wr["in 4MB"] += bool(ok)
            wr["imem load"] += any(d[0] == "R" and d[2] & 0x1000 for d in s.dma)
            wr["total"] += 1
            for w in ok[:2]:
                hits.append((f, end, w[0], w[1], w[2], w[3], w[4].hex(), why[0], why[1], why[2]))
    print("RESULT" + json.dumps(dict(seed=seed, stops=stops, writes=wr, hits=hits)))


if sys.argv[1] == "--worker":
    worker(int(sys.argv[2]), int(sys.argv[3]))
    sys.exit()
out, frames, seeds = sys.argv[1], sys.argv[2], sys.argv[3:]
procs, res = [], []
for s in seeds[:6]:
    procs.append((s, subprocess.Popen([sys.executable, __file__, "--worker", frames, s], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
for s, p in procs:
    o, e = p.communicate(timeout=560)
    line = [v for v in o.splitlines() if v.startswith("RESULT")]
    if line:
        res.append(json.loads(line[0][6:]))
    else:
        print("seed", s, "failed", e[-400:])
json.dump(res, open(out, "w"))
from rsp_lib import symbolize  # noqa: E402
tot, st = collections.Counter(), collections.Counter()
for r in res:
    tot.update(r["writes"])
    st.update(r["stops"])
print(dict(tot))
print(st.most_common(40))
seen = collections.Counter()
for r in res:
    for h in r["hits"]:
        seen[(h[2], h[3], h[4], h[5], h[7], hex(h[8]))] += 1
print("distinct writes inside 4 MB:", len(seen))
for k, n in seen.most_common(60):
    print(f"  {n:4d} x dram {k[0]:06x} {symbolize(k[0])} len {k[1]:x} rows {k[2] + 1} skip {k[3]:x} stop {k[4]} {k[5]}")
