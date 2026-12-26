"""H-0005 control. RESEARCH ONLY, RAM writes: does a far sound source on its own reach the bad pan?

Points the sound bank entry of the sound being played at a scratch vector (x, 0, z) and reads the note pan.
This checks the threshold computed from source and shows that the logger would have caught a bad pan.
    python scripts/far_control.py runs/castle_headset.json runs/far_control.json
"""
import json
import sys

import far_lib as F
from n64 import N64, sym
from tas import Tas

movie, out = sys.argv[1:3]
m = N64()
base = Tas.load_movie(movie)
m.movie(base)
while m.polls < len(base):
    m.frame()
start = m.save()

# Scratch vector: the raw data of a freed object slot.
raw = m.read(F.OBJ, F.OBJ_N * F.OBJ_SIZE)
free = [i for i in range(F.OBJ_N) if not raw[i * F.OBJ_SIZE + 0x75] & 1]
SCRATCH = F.OBJ + free[-1] * F.OBJ_SIZE + 0x100

rows = []
for x, z in [(-60000, 22000), (-79000, 22000), (-79700, 22000), (-79950, 22000), (-90000, 30000), (-90000, 10000),
             (90000, 22000), (1_600_000, 22000), (1_640_000, 22000)]:
    m.load(start)
    w = F.Watch(m)
    w.attach()
    sfx, at = [], []

    def hook(pc):
        note, pan = m.reg(4) & 0xFFFFFFFF, F.bits(m.reg(6))
        layer = m.u32(note + 0x2C)
        if m.u8(note) & 1 and "sfx" in w.source(layer):
            sfx.append(pan)
            at.append(m.polls - polls)

    m.on_cpu([F.SET_PAN], hook)
    polls = m.polls
    m.movie([0] * polls + [0x40000000 if i % 20 < 3 else 0 for i in range(60)])      # B taps, to make sounds
    limit = m.vi + 200                 # a derailed RSP can stop the game, so never wait for polls alone
    while m.polls < polls + 60 and m.vi < limit:
        for i, v in enumerate((float(x), 0.0, float(z))):
            m.wf32(SCRATCH + 4 * i, v)
        for b in range(10):
            i = m.u8(F.CURSOUND + b)
            if i != 0xFF:
                for k in range(3):
                    m.w32(F.BANKS + (b * 40 + i) * 0x1C + 4 * k, SCRATCH + 4 * k)
        m.frame()
    bad = sum(1 for p in sfx if -128 <= int(p * 10) < 0 or 128 <= int(p * 10) < 256)
    rows.append({"x": x, "z": z, "sfx_pans": len(sfx), "min": min(sfx, default=None), "max": max(sfx, default=None),
                 "negative_table_index": bad, "game_frames": m.polls - polls,
                 "first_bad_frame": next((f for p, f in zip(sfx, at) if -128 <= int(p * 10) < 0 or 128 <= int(p * 10) < 256), None)})
    print(rows[-1], flush=True)
json.dump({"forced": True, "movie": movie, "scratch": hex(SCRATCH), "rows": rows}, open(out, "w"), indent=1)
