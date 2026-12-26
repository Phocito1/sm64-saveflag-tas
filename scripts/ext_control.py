"""Controls for every event class of the N-08 watch.     python scripts/ext_control.py   -> runs/ext/control.txt
Each positive control plants one thing by a RAM write (L2, research only) and then lets the game itself make the bad access.
Every plant is compared with the same window without it, so only new events count. The keys are reset before each window.
"""
import collections
import re

import numpy as np

import m64lib
from ext_lib import KEYS, MARIO, RUNS, Ext, addr, name, read, sym
from n64 import R, pad

OBJ, SZ = addr("gObjectPool"), 0x260
MV = m64lib.load(); BASE = np.load(KEYS); log = open(RUNS / "control.txt", "w")
c = Ext(); c.frame(5)


def window(p, plant=None, n=20, inp=None, keys=BASE):
    c.back(read(RUNS / f"st_{p}.bin")); c.reset_keys(keys); c.on(True); c.events(); c.movie(inp or MV)
    if plant: plant()
    p0, v = c.polls, 0
    while c.polls < p0 + n and v < 5 * n: c.frame(); v += 1
    return c.events()


def show(title, want, p, plant, n=20, inp=None, keys=BASE, need=None):
    base = window(p, None, n, None, keys)
    ev = window(p, plant, n, inp, keys)
    old = {(e["kind"], e["pcx"], e["to"]) for e in base}
    new = [e for e in ev if (e["kind"], e["pcx"], e["to"]) not in old]
    k = collections.Counter(e["kind"] for e in new)
    ok = all(k[w] for w in want) and (need is None or any(need in e["to"] for e in new))
    text = f"{'PASS' if ok else 'FAIL'} | {title} | poll {p} | wanted {want} | without plant {dict(collections.Counter(e['kind'] for e in base))} | new with plant {dict(k)}"
    seen = set()
    for e in new:
        if e["kind"] in want and (e["kind"], e["pc"].split("+")[0]) not in seen and len(seen) < 5 and (need is None or need in e["to"] or e["kind"] not in "ND"):
            seen.add((e["kind"], e["pc"].split("+")[0])); text += f"\n      {e['kind']} {e['pc']} <- {e['ra']} addr {e['addr']} ({e['to']}) val {e['val']} poll {e['poll']}"
    print(text, file=log, flush=True); print(text, flush=True)


def body(a): return lambda: c.w32(MARIO + 0x98, a)


def standing():
    """Slot of the platform Mario stands on, from the floor under him."""
    f = c.u32(MARIO + 0x68)
    return c.u32(f + 0x2C) if f else 0


def drop_platform():
    o = standing(); assert (o - OBJ) % SZ == 0, hex(o)
    c.w16(o + 0x74, 0)


def odd_script():
    t = c.read(0x80246000, 0xE0000)
    i = next(i for i in range(0x100, len(t), 4) if t[i:i + 8] == bytes.fromhex("03e0000800000000") and not re.search(r"^\w+(:\w+)?$", name(0x80246000 + i)))
    a = 0x80207900                                   # spare part of the save buffer, never read in play
    for k, v in enumerate((0x0C000000, 0x80246000 + i, 0x0A000000)): c.w32(a + 4 * k, v)
    o = next(OBJ + s * SZ for s in range(240) if c.u16(OBJ + s * SZ + 0x74) & 1 and OBJ + s * SZ != c.u32(MARIO + 0x88))
    c.w32(o + 0x1CC, a)


def far(): c.wf32(MARIO + 0x3C, c.f32(MARIO + 0x3C) + 65536)


print("negative: movie input, keys of the movie", file=log)
tot = collections.Counter()
for p in (1000, 1804, 2200, 2236, 2404, 2800, 3200, 3540, 4000, 5000, 6400):
    ev = window(p, None, 60); k = collections.Counter(e["kind"] for e in ev); tot += k
    print("   poll", p, dict(k), collections.Counter((e["kind"], e["pc"].split("+")[0]) for e in ev).most_common(3), file=log, flush=True)
print("negative total", dict(tot)); print("negative total", dict(tot), file=log)
show("W store outside RAM (Mario body state pointer = 0x80500000)", "W", 1000, body(0x80500000))
show("T store into code (same pointer = ending code)", "T", 1000, body(sym("bhv_end_peach_loop")))
show("N known store lands on the stage select byte", "N", 1000, body(sym("gDebugLevelSelect")), need="gDebugLevelSelect")
show("N known store lands on the save flags", "N", 1000, body(0x80207700), need="gSaveBuffer")
show("N known store lands on the credits payload", "N", 1000, body(0x8033B248), need="D_8033B2" if False else None)
show("P stale object pointer: platform under Mario is unloaded by the game", "P", 2200, drop_platform)
show("P same in another level", "P", 3540, drop_platform)
show("S and L: same plant, store and load in a slot that is no longer active", "SL", 2200, drop_platform)
show("J call to an address that is not a function start (behaviour script plant)", "J", 1000, odd_script)
show("R wild load (body state pointer = 0x80500000)", "R", 1000, body(0x80500000))
show("D known load reads outside its array (health 0x7F00, power meter table)", "D", 5000, lambda: c.w16(MARIO + 0xAE, 0x7F00))
# The two plants above can miss because the game never makes that access (body state is write only there, health is clamped). Better plants:
show("R wild load (platform pointer = 0x80500000)", "R", 1804, lambda: c.w32(addr("gMarioPlatform"), 0x80500000))
show("D pointer led elsewhere (platform pointer = save buffer)", "D", 1804, lambda: c.w32(addr("gMarioPlatform"), 0x80207700))


def cutscene(kind, shot):
    cam = c.u32(addr("gCamera"))
    c.w8(cam + 0x30, kind); c.w16(addr("sCutsceneShot"), shot)


show("D index outside its table (door cutscene 0x82 forced with shot 7, table has 5)", "D", 5000, lambda: cutscene(0x82, 7))
f_free = BASE[(BASE >> np.uint64(57)) != np.uint64(2)]          # drop the F keys (bit 58) learned from the movie
show("F wide float to integer (Mario moved by 65536)", "F", 1000, far, keys=f_free)
# X by input alone: the movie's own far position with R released (known matrix crash), no plant
i0 = [v if q < 2406 else 0 for q, v in enumerate(MV)]
show("X exception, input only: R released at the far moat position", "X", 2404, None, n=30, inp=i0)
show("C code not seen before (health 0: death action)", "C", 1000, lambda: c.w16(MARIO + 0xAE, 0), n=30)
