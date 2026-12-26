"""S-04: which bytes of RAM steer the second task, offline. python scripts/aw_bytes.py runs/aw/base.pkl"""
import pickle
import struct
import sys
from aw_model import begin, odd, brief
from check import Sim
from pair_model import simulate
q, sim = pickle.load(open(sys.argv[1], "rb")), Sim()
ram, d, im = begin(q["starts"][1])
lst = q["starts"][1]["lst"]
sig = lambda r, lim=60000: [tuple(x[:6]) for x in odd(simulate(sim, r, d, im, lim))][:4]
ref = sig(ram)
log = simulate(sim, ram, d, im, 60000)
k = next(i for i, x in enumerate(log) if x[4])
print("DMAs before the first odd one", k, "of which list chunks", [hex(x[1]) for x in log[:k] if x[2] == 0x380 and not x[0]][-3:])
print("around", [tuple(hex(v) for v in x[:6]) for x in log[k - 6:k + 6]])
chunks = [x[1] for x in log[:k] if x[2] == 0x380 and not x[0]]
a = chunks[-1]
print("commands of the last chunk before it")
for i in range(0, 0x140, 8):
    print("   ", hex(a + i), "%08x %08x" % struct.unpack(">2I", ram[a + i:a + i + 8]))
hot = []
for z in range(0x1D7D80, 0x1DBB80, 4):
    r2 = bytearray(ram)
    for y in range(z, z + 4):
        r2[y] ^= 0x55
    s = sig(bytes(r2))
    if s != ref:
        hot.append(z)
        last = 0x1D7D80 + 3 * 0xF80
        dm = (0x7C0 + z - last) & 0xFFF if z >= last else None
        print("hot", hex(z), "now", ram[z:z + 4].hex(), "dmem", hex(dm) if dm is not None else "-", "->", [tuple(hex(v) for v in x[1:5]) for x in s[:3]])
print("hot words", len(hot))
