"""S-07 offline tables for s07_plan.cpp: game sine and arctan tables from the decomp, coarse floor map of the Vanish Cap level (32 units). No emulator."""
import re, struct, sys
sys.path.insert(0, r"C:\data\N64\search")
from mov_geom import Level
txt = open(r"C:\data\N64\external\sm64\include\trig_tables.inc.c").read()
i = txt.index("gArctanTable")
atan = [int(v, 0) for v in re.findall(r"0x[0-9A-Fa-f]+", txt[i:])][1:]
sine = [float(v) for v in re.findall(r"-?\d+\.\d+(?:[eE][-+]?\d+)?", txt[:i])]
print("arctan", len(atan), atan[:4], atan[1024], len(atan), "sine", len(sine), sine[1], sine[1024])
g = Level("vcutm", 1)
m = bytearray(512 * 512)
for a in range(512):
    for b in range(512):
        x, z = -8192 + 32 * a + 16, -8192 + 32 * b + 16
        f = g.floor(x, -700, z)
        m[a * 512 + b] = 0 if f is None else 1
with open(r"C:\data\N64\runs\s07\tables.bin", "wb") as f:
    f.write(struct.pack("<5120f", *sine[:5120])); f.write(struct.pack("<1025H", *atan[:1025])); f.write(m)
print("floor cells", sum(m), "of", len(m))

