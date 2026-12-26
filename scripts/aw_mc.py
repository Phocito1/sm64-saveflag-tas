"""S-04: how often would the second task end quickly if the reverb held another sound? Offline, seed 1. Echo content is taken from the same buffer at other
offsets and scaled, so it is only a rough guess at what other inputs can give.   python scripts/aw_mc.py runs/aw/base.pkl <n>"""
import collections
import pickle
import random
import struct
import sys
from aw_model import begin, odd
from check import Sim
from pair_model import simulate
q, sim, rng = pickle.load(open(sys.argv[1], "rb")), Sim(), random.Random(1)
ram, d, im = begin(q["starts"][1])
A, N = 0x1DAC00, 0xF80
ring = struct.unpack(">6144h", ram[0x1D8E00:0x1DBE00])
res = collections.Counter()
for g in (1, .5, .2, .05):
    c, ex = collections.Counter(), {}
    for _ in range(int(sys.argv[2])):
        o, s = rng.randrange(6144 - N // 2), rng.choice((-1, 1)) * g * rng.uniform(.5, 1.5)
        w = [max(-32768, min(32767, int(v * s))) for v in ring[o:o + N // 2]]
        r = bytearray(ram)
        r[A:A + N] = struct.pack(f">{N // 2}h", *w)
        log = simulate(sim, bytes(r), d, im, 400000)
        z = odd(log)
        wr = [x for x in z if x[0]]
        k = (sim.why, "few long reads" if sum(1 for x in z if x[4]) < 60 else "many", "writes nothing" if not wr else "writes above 4 MB only" if all(x[1] >= 0x400000 for x in wr) else "writes in RAM")
        c[k] += 1
        ex.setdefault(k, (w[(0x1DB5B0 - A) // 2:(0x1DB5B0 - A) // 2 + 4], [hex(x[1]) for x in z][:4]))
    print("gain", g)
    for k, n in c.most_common():
        print("   ", n, k, ex[k])
