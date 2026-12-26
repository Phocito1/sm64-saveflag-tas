"""S-20 step 1: all program sources whose bytes leave the reset timer alone (0 or above 127) and set the debug byte. python scripts/pc_list4.py -> runs/pc/list.g.json (audio byte 0 first), list.h.json"""
from pc_lib import *
import random
rom = (ROOT / "roms/baserom.us.z64").read_bytes(); im = rom[0xE7740 - 0x80:0xE7740 - 0x80 + 0x1000]; g, h = [], []; c = collections.Counter()
for T in (0x32D560, 0x32D568, 0x32D570, 0x32D578, 0x32D580):
    for s in range(0, 0x1000, 8):
        b = lambda a: im[(s + a - T) & 0xFFF]
        if b(0x32D58C) and (b(0x32D584) == 0 or b(0x32D584) > 127):
            mute = T > 0x32D57C or b(0x32D57C) == 0; c[hex(T), mute] += 1; (g if mute and T < 0x32D580 else h).append((T, 0x1000 | s, 0x41))
random.Random(4).shuffle(h); json.dump(g, open(D / "list.g.json", "w")); json.dump(h, open(D / "list.h.json", "w")); print(len(g), len(h), dict(c))
