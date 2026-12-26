"""Input only, nothing forced: can one controller put the target address word 0x0033B250 into RDRAM?
Buttons 0x0033 = L + R + C-left + C-right, stick x = -78 (0xB2), y = 80 (0x50). Also tries the data word 0x0017 0x0001."""
from pay_lib import *

m = castle(extra=60)
for label, pad, word in (("address", (0x0033, -78, 80), "0033b250"), ("data", (0x0017, 0, 1), "00170001")):
    before = m.rdram()
    m.pad(*pad)
    m.frame(12)
    ram, w = m.rdram(), bytes.fromhex(word)
    i, hits = -1, []
    while (i := ram.find(w, i + 1)) >= 0:
        if before[i:i + 4] != w:
            hits.append((f"{i:06x}", "offset mod 8 = %d" % (i % 8), ram[(i & ~7):(i & ~7) + 8].hex()))
    print(label, word, "new places:", hits)
    print("  gControllerPads", rd(m, sym("gControllerPads"), 24).hex(), "| action", f"{m.u32(M + 0xC):08x}")
    held = 0
    for _ in range(60):
        m.frame()
        held += any(m.rdram(int(h[0], 16), 4) == w for h in hits)
    print("  VIs of the next 60 with the word in at least one of these places:", held)
    m.pad()
    m.frame(30)
for n in ("__osContPifRam", "__osPfsPifRam", "D_80365CE0"):
    try:
        print(n, hex(sym(n)))
    except KeyError:
        pass
