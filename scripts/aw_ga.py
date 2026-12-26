"""S-04 step 3: breed the known inputs that write the flags, to get other second tasks behind the same first write.
SEARCH ONLY: every try starts from a save state made in this process (L2).   python scripts/aw_ga.py <seconds> <seed> <out prefix>
Edits: move a stick-back poll (the speed stays the same), C buttons late, C-up early, take a range of polls from another known input.
Log <prefix>.<seed>.jsonl: every try that kept the write (door bit or not). Workers read each other's logs, so new inputs become parents."""
import collections
import glob
import json
import pathlib
import random
import sys
import time
import rsp_vk  # noqa: F401
import m64lib
from aw_model import begin, odd
from aw_run import md, HEAD, R
from check import Sim
from n64 import N64, sym
from pair_model import simulate
seconds, seed, pre = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
out, log = pathlib.Path(f"{pre}.{seed}.jsonl"), open(f"{pre}.{seed}.log", "a")
rng = random.Random(f"{seed}/{sum(1 for _ in open(out)) if out.exists() else 0}")
f = open(out, "a")
head = m64lib.headset()[:HEAD]
parents = [tuple(json.loads(l)["tail"]) for l in open("runs/aw/known.jsonl") if "acd_" not in l and len(json.loads(l)["tail"]) == 68]
m, sim, T, AT = N64(), Sim(), sym("gGlobalTimer"), sym("gAudioTask")
m.movie(head + [R] * 3000)
while m.polls < HEAD:
    m.frame()
state = m.save()
print("state poll", m.polls, "vi", m.vi, "parents", len(parents), file=log, flush=True)
CD, CU, B0 = 4 << 16, 8 << 16, 0xB0
I = lambda p: p - HEAD - 1


def snap():
    ost = m.read(m.u32(AT), 0x50)
    return dict(ram=m.rdram(), dmem=m.rsp_mem(), ost=ost, lst=(int.from_bytes(ost[48:52], "big") & 0xFFFFFF, int.from_bytes(ost[52:56], "big")))


def play(tail):
    m.load(state)
    m.movie(head + [int(v, 16) for v in tail] + [R] * 3000)
    m.dma_log(True)
    first, v0 = None, m.vi
    while m.polls < 2315 and m.vi < v0 + 170:
        s = snap() if first else None
        m.frame()
        lg = m.dma_log(True)
        new = [x for x in lg if x[4]]
        if first is None:
            if not new:
                continue
            k = new[0][7]
            i = next(i for i, x in enumerate(lg) if x[4])
            first = dict(vi=m.vi, poll=m.polls, read=hex(new[0][1]), w=[[hex(x[1]), x[3] + 8, x[4]] for x in lg[i:] if x[0] and x[7] == k][:4], flags=f"{m.u32(0x80207708):08x}")
            if not any(x[0] == "0x2076f0" and x[2] == 0 for x in first["w"]):
                return first, None, None
            if all(x[7] == k for x in new):
                continue
            return first, dict(why="same frame"), None
        if not new:
            if m.vi > first["vi"] + 3:
                return first, None, None
            continue
        ram, d, im = begin(s)
        z = odd(simulate(sim, ram, d, im, 200000))
        return first, dict(why=sim.why, read=[hex(x[1]) for x in z if not x[0]][:3], w=[hex(x[1]) for x in z if x[0]][:4], hot=ram[0x1DB5B0:0x1DB5B8].hex(), end=hex(sum(s["lst"])), size=ram[0x1DB5B4:0x1DB5B8].hex()), s
    return first, None, None


def mutate():
    t = [int(v, 16) for v in rng.choice(parents)]
    names = []
    for _ in range(rng.choice((1, 1, 2, 2, 3))):
        z = rng.random()
        if z < .4:
            js = [i for i in range(I(2251), I(2291)) if (i + HEAD + 1) % 2 and t[i] & 0x80000000 == 0]
            a = [i for i in js if t[i] & 0xFFFF == B0]
            b = [i for i in js if t[i] & 0xFFFF == 0]
            if a and b:
                i, j = rng.choice(a), rng.choice(b)
                t[i], t[j] = t[i] & ~0xFFFF, t[j] | B0
                names.append("move")
        elif z < .75:
            i = rng.randint(I(2296), I(2310))
            t[i] ^= CD
            if rng.random() < .5:
                t[min(I(2310), max(I(2296), i + rng.choice((-2, -1, 1, 2, 3))))] ^= CD
            names.append("cdown")
        elif z < .85:
            t[rng.randint(I(2270), I(2292))] ^= CU
            names.append("cup")
        else:
            o = [int(v, 16) for v in rng.choice(parents)]
            a = rng.choice((I(2251), I(2268), I(2281), I(2292), I(2296), I(2302)))
            t = t[:a] + o[a:]
            names.append("cross")
    return tuple(f"{v:08x}" for v in t), names


n, seen, dist, t0, sizes = collections.Counter(), set(parents), collections.Counter(), time.time(), {}
while time.time() - t0 < seconds:
    if n["tries"] % 60 == 59:
        for g in glob.glob(pre + ".*.jsonl"):
            if sizes.get(g) != pathlib.Path(g).stat().st_size:
                sizes[g] = pathlib.Path(g).stat().st_size
                for l in open(g):
                    if l.endswith("\n"):
                        p = tuple(json.loads(l)["tail"])
                        if p not in parents:
                            parents.append(p)
    t, names = mutate()
    if t in seen:
        continue
    seen.add(t)
    n["tries"] += 1
    a, b, s = play(t)
    n["derails"] += a is not None
    if a and any(x[0] == "0x2076f0" and x[2] == 0 for x in a["w"]):
        key = bool(int(a["flags"], 16) & 0xA0)
        n["write"] += 1
        n["door bit"] += key
        slot = b["read"][0] if b and b.get("read") else "-"
        dist[a["flags"], slot, b.get("hot") if b else "-"] += 1
        alive = None
        if key and (b is None or b["why"] != "LIMIT" or int(b["size"][3], 16) < 6 and "8000" < b["size"][:4]):
            n["door bit, second ends by the model"] += 1
            t1, v1 = m.u32(T), m.vi
            while m.vi < v1 + 900:
                m.frame()
                if m.u32(T) - t1 > 150:
                    break
            alive = m.u32(T) - t1
            n["goes on"] += alive > 100
            if alive > 100:
                print("GOES ON", a, b, "game frames", alive, "after", m.vi - v1, "flags now", f"{m.u32(0x80207708):08x}", file=log, flush=True)
        f.write(json.dumps(dict(tail=list(t), flags=a["flags"], first=a, second=b, alive=alive, how=names)) + "\n")
        f.flush()
    if n["tries"] % 100 == 0:
        print(round(time.time() - t0), dict(n), "distinct (flags, slot, echo)", len(dist), "parents", len(parents), file=log, flush=True)
print("DONE", round(time.time() - t0), dict(n), "distinct", len(dist), file=log, flush=True)
