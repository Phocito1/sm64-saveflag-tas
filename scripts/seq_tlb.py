"""RESEARCH ONLY (forced write, L2): is the "erase file -1" crash really a trip through the TLB refill vector in RDRAM?

    python scripts/seq_tlb.py <hook | nohook> <out.txt>
Plays runs/seq/erase.json (input only). With "hook", 32 bytes at RDRAM 0 are replaced just before the last click, through the uncached
window as an RSP DMA would: a small handler that notes itself at 0x80000040 (unused space between the vectors), steps EPC over the bad store and returns.
If the menu then lives on, the CPU did execute bytes at RDRAM 0. "nohook" is the control.
"""
import json
import sys

from n64 import N64
from seq_lib import fault

rec = json.load(open("runs/seq/erase.json"))
log = open(sys.argv[2], "w")
m = N64()
m.movie(rec + [0] * 400)
while m.polls < len(rec) - 8:
    m.frame()
if sys.argv[1] == "hook":
    code = [0x401A7000,   # mfc0 k0, EPC
            0x275A0004,   # addiu k0, k0, 4
            0x409A7000,   # mtc0 k0, EPC
            0x3C1BA000,   # lui k1, 0xA000
            0xAF7A0040,   # sw k0, 0x40(k1)
            0x00000000,
            0x42000018,   # eret
            0x00000000]
    for i, w in enumerate(code):
        m.w32(0xA0000000 + 4 * i, w)
last = still = 0
while m.polls < len(rec) + 200 and still < 400:
    m.frame()
    still = still + 1 if m.polls == last else 0
    last = m.polls
line = (f"{sys.argv[1]} polls {m.polls} of {len(rec)} vi {m.vi} {'alive' if still < 400 else 'CRASH'} {fault(m)} "
        f"handler saw EPC+4 {m.u32(0xA0000040):08x} erase msg {m.u8(0x801A7D34)}")
print(line)
print(line, file=log)
