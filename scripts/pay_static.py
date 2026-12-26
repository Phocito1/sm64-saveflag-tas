"""Read-only. Static payload blocks in RDRAM at first control in Castle Grounds (input-only state), and existing 8-byte
words that would act as audio commands addressing the target. Writes runs/pay_static.json."""
import json
import struct
from collections import Counter
from pay_lib import *

m = castle(extra=60)
ram = m.rdram()
W, J, cmds = [], Counter(), []
for a in range(0, len(ram), 8):
    h = struct.unpack_from(">4H", ram, a)
    if h[1] in (0x15, 0x17) and 1 <= h[2] <= 0x7FFF:
        W.append((a, ram[a:a + 8].hex(), h[1], h[2]))
    # RESAMPLE, SAVEBUFF, ADPCM, ENVMIXER all DMA to the address in the second word (rsp/audio.s)
    if (h[0] >> 8 & 0x7F) in (1, 3, 5, 6):
        t = (h[2] << 16 | h[3]) & 0xFFFFFF
        if 0x33B170 <= t < 0x33B258:
            cmds.append((f"{a:06x}", ram[a:a + 8].hex()))
for lim in (1, 2, 10, 30, 60, 300, 0x7FFF):
    print(f"timer <= {lim}: op 0x17 {sum(w[2] == 0x17 and w[3] <= lim for w in W)}, op 0x15 {sum(w[2] == 0x15 and w[3] <= lim for w in W)}")
print("timer 1:", [(f"{a:06x}", v) for a, v, o, t in W if t == 1])
by = Counter(a % 0x1000 for a, v, o, t in W if t <= 60)
print("commands whose address falls in 33b170..33b257:", len(cmds), cmds[:20])
clean = [(f"{a:06x}", v) for a, v, o, t in W if t <= 300]
json.dump(dict(blocks=clean, commands=cmds), open(ROOT / "runs/pay_static.json", "w"))
low = rd(m, 0, 0x400)
print("low memory 0x000-0x3ff non-zero words:", sum(low[i:i + 4] != b"\0\0\0\0" for i in range(0, 0x400, 4)))
for i in (0, 0x80, 0x100, 0x180, 0x300):
    print(f"{i:03x}", low[i:i + 0x20].hex())
print("0x8c0", rd(m, 0x8C0, 0x40).hex())
