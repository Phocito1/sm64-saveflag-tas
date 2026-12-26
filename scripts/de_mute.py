"""S-13, offline: how many real 32-byte blocks do two jobs in one write? sAudioEnabled (s8 0x32D57C) = 0 means handle_vblank starts no more audio tasks, so the later derailed tasks (the ones that stop the game in ii8) never run;
gDebugLevelSelect (0x32D58C) != 0 opens the stage select. gResetTimer (0x32D584) must stay 0. gShowDebugText (0x32D598) only matters for the S-07 exit."""
from de_lib import *
pool = [bytes.fromhex(x) for x in json.load(open(ROOT / "runs/bs/pool.json"))]; n = len(pool); keep = {}
for a in range(0x32D560, 0x32D590, 8):
    g = lambda d, x: d[x - a] if a <= x < a + 32 else None
    au, rs, db, tx = ([g(d, x) for d in pool] for x in (0x32D57C, 0x32D584, 0x32D58C, 0x32D598))
    c = lambda f: sum(map(f, zip(au, rs, db, tx)))
    sel = c(lambda v: v[2] not in (0, None) and not v[1]); selx = c(lambda v: v[2] not in (0, None) and not v[1] and not v[3]); both = c(lambda v: v[0] == 0 and v[2] not in (0, None) and not v[1]); mute = c(lambda v: v[0] == 0 and not v[1])
    print(hex(a), "of", n, "select, reset timer 0:", sel, "| also text byte 0:", selx, "| audio off, reset timer 0:", mute, "| audio off AND select:", both, flush=True)
    if both: keep[a] = [d.hex() for d, v in zip(pool, zip(au, rs, db)) if v[0] == 0 and v[2] and not v[1]]
print({hex(a): (len(v), len(set(v)), v[:4]) for a, v in keep.items()})
json.dump([(a, d) for a, v in keep.items() for d in v], open(O / "mute.32.json", "w"))
