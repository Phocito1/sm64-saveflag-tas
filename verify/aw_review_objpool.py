"""Skeptic: do the object list, Mario and the camera differ between the new run and v2 at equal polls? (256-byte blocks)"""
import json
import sys
sys.path.insert(0, "scripts")
from n64 import sym
a, b = (json.load(open(f"runs/aw_review/full_{n}.txt.pages.json")) for n in ("aw1", "v2"))
for name, size in (("gObjectPool", 240 * 0x260), ("gMarioStates", 0xC8), ("gLakituState", 0xBC), ("gSaveBuffer", 0x200), ("gRandomSeed16", 2)):
    try:
        s = sym(name) & 0xFFFFFF
    except KeyError:
        print(name, "not in the map")
        continue
    print(name, hex(s), {p: [hex(i << 8) for i in range(s >> 8, (s + size - 1 >> 8) + 1) if a[p][i] != b[p][i]] for p in a})
