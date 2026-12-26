"""S-04 step 2: change inputs BEFORE the write so that the echo (reverb) the second derailed task reads is another one, and keep the first write.
SEARCH ONLY: each try starts from a save state made in this process (L2). The second task is judged offline from the RAM at its start, then watched for 260 frames.

    python scripts/aw_search.py <movie json> <seconds> <seed> <out prefix> [from poll, default 2262] [derail poll of the base, default 2311]
Log: <out prefix>.<seed>.jsonl, one line per try that kept a door bit; counts in <out prefix>.<seed>.log. Seeded; a restart goes on with a new part of the seed."""
import collections
import json
import pathlib
import random
import sys
import time
import rsp_vk  # noqa: F401
from aw_model import begin, odd
from aw_run import entries, md
from check import Sim
from n64 import N64, sym
from pair_model import simulate

src, seconds, seed, pre = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
P0 = int(sys.argv[5]) if len(sys.argv) > 5 else 2262
PD = int(sys.argv[6]) if len(sys.argv) > 6 else 2311
LIM = 200000                                              # long enough to tell a quick end from the endless ones, see runs/aw/mc_base.txt
CU, CD, CL, CR, L = (x << 16 for x in (8, 4, 2, 1, 0x20))
base = entries(dict(base=src))
out = pathlib.Path(f"{pre}.{seed}.jsonl")
part = sum(1 for _ in open(out)) if out.exists() else 0
rng, f, log = random.Random(f"{seed}/{part}"), open(out, "a"), open(f"{pre}.{seed}.log", "a")
m, sim, T, AT = N64(), Sim(), sym("gGlobalTimer"), sym("gAudioTask")
m.movie(base + [0] * 3000)
while m.polls < P0:
    m.frame()
state = m.save()
print("state at poll", m.polls, "vi", m.vi, "part", part, file=log, flush=True)


def snap():
    ost = m.read(m.u32(AT), 0x50)
    return dict(ram=m.rdram(), dmem=m.rsp_mem(), ost=ost, lst=(int.from_bytes(ost[48:52], "big") & 0xFFFFFF, int.from_bytes(ost[52:56], "big")))


def play(e):
    m.load(state)
    m.movie(e + [0] * 3000)
    m.dma_log(True)
    first = None
    while m.polls < PD + 3:
        s = snap() if first is not None or m.polls >= PD - 1 else None
        m.frame()
        lg = m.dma_log(True)
        new = [x for x in lg if x[4]]
        if not new:
            if first is not None and m.vi > first["vi"] + 4:
                return first, None, None
            continue
        if first is None:
            k = new[0][7]
            i = next(i for i, x in enumerate(lg) if x[4])
            first = dict(k=k, vi=m.vi, poll=m.polls, read=[hex(q) for q in new[0][1:5]], w=[[hex(x[1]), x[3] + 8, x[4]] for x in lg[i:] if x[0] and x[7] == k][:4], flags=m.u32(0x80207708))
            if len({x[7] for x in new}) == 1:
                continue
        if s is None or not (any(x[0] == '0x2076f0' for x in first['w']) and first['flags'] & 0xA0):
            return first, None, None
        ram, d, im = begin(s)
        lg2 = simulate(sim, ram, d, im, LIM)
        z = odd(lg2)
        sec = dict(why=sim.why, instr=sim.instr, long=sum(1 for x in z if x[4]), read=[hex(x[1]) for x in z if not x[0]][:4], w=[[hex(x[1]), x[3] + 8, x[4]] for x in z if x[0]][:8],
                   hot=ram[0x1DB5B0:0x1DB5B8].hex() + " " + ram[0x1DB5D0:0x1DB5D4].hex() + " " + ram[0x1DB980:0x1DB984].hex(), end=hex(sum(s["lst"])))
        return first, sec, s
    return first, None, None


def edits():
    e, ch = list(base), {}
    for _ in range(rng.choice((1, 1, 2, 2, 3, 4))):
        kind = rng.random()
        if kind < .75:
            p = rng.randint(P0 + 1, PD - 2)
            e[p - 1] ^= rng.choice((CD, CD, CU, CL, CR))
        elif kind < .9:                                   # shorter or longer stick, same direction
            p = rng.randint(max(P0 + 1, PD - 12), PD - 1)
            v = e[p - 1]
            x, y = ((v >> 8 & 255) ^ 128) - 128, ((v & 255) ^ 128) - 128
            g = rng.choice((0, .3, .5, .7, .9, 1.1, 1.3))
            x, y = (max(-128, min(127, round(q * g))) for q in (x, y))
            e[p - 1] = v & ~0xFFFF | (x & 255) << 8 | y & 255
        else:
            p = rng.randint(max(P0 + 1, PD - 12), PD - 1)
            e[p - 1] = e[p - 1] & ~0xFFFF | rng.choice((-80, 0, 80)) % 256 << 8 | rng.choice((-80, 0, 80)) % 256
        if e[p - 1] != base[p - 1]:
            ch[p] = f"{e[p - 1]:08x}"
        else:
            ch.pop(p, None)
    return e, ch


n, seconds_seen, t0, seen = collections.Counter(), collections.Counter(), time.time(), set()
a, b, _ = play(base)
print("base from the state", a, b, file=log, flush=True)
while time.time() - t0 < seconds:
    e, ch = edits()
    if not ch or str(sorted(ch.items())) in seen:
        continue
    seen.add(str(sorted(ch.items())))
    n["tries"] += 1
    a, b, s = play(e)
    if a is None:
        n["no derail"] += 1
    else:
        n["derails"] += 1
        hit = any(x[0] == "0x2076f0" and x[2] == 0 for x in a["w"])
        n["write kept"] += hit
        if hit:
            key = bool(a["flags"] & 0xA0)
            n["door bit"] += key
            n["door bit, base flags"] += a["flags"] == 0x80DEB6B2
            if b:
                n["door bit, second " + b["why"]] += key
                seconds_seen[b["hot"]] += 1
            else:
                n["door bit, no second derail"] += key
            alive = None
            if key and (b is None or b["why"] == "BREAK"):
                t1, v1 = m.u32(T), m.vi
                while m.vi < v1 + 260:
                    m.frame()
                alive = m.u32(T) - t1
                n["goes on from the state"] += alive > 80
            if key:
                f.write(json.dumps(dict(set=ch, base=src, flags=f"{a['flags']:08x}", first=a, second=b, alive=alive)) + "\n")
                f.flush()
    if n["tries"] % 100 == 0:
        print(round(time.time() - t0), dict(n), "distinct echoes with the write", len(seconds_seen), file=log, flush=True)
print("DONE", round(time.time() - t0), dict(n), "distinct echoes with the write", len(seconds_seen), file=log, flush=True)
