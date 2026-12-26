"""RESEARCH ONLY (L2: framebuffer pixels poked, save state). Can the raw controller data be the RSP's command list?

    python scripts/imm_padlist.py <1 or 2>
Trigger: entry 11 of runs/mov_vc_trigger_list.json (input only, survives with real pictures). One video frame before the list-end read the
state is saved. Then pixels of framebuffer 1 are poked so that the first picture command reloads the list pointer with 0x367050
(__osContPifRam) and size 8. The one command there is whatever the controller sends: FF010401 <buttons, x, y>.
Pad L+R+C-left+C-right, stick (-78, 80) reads as 0033B250. Compared with a neutral pad and with unpoked pixels.
"""
import rsp_vk  # noqa: F401
from imm_survive import entries
from n64 import CL, CR, L, N64, R, pad, sym

HOLD, SPELL = 0x00100000, pad(L | R | CL | CR, -78, 80)
G, CRED, PIF = sym("gGlobalTimer"), sym("gCurrCreditsEntry"), sym("__osContPifRam")
e, first, _ = entries(11, False)


def prepare(value, frm, nth):
    """Same movie, but from poll `frm` on for 3 polls the controller sends `value`."""
    m = prepare.m
    m.load(prepare.s0)
    x = e + [HOLD] * 5000
    for k in range(frm, frm + 2):
        x[k] = value | (HOLD if value != SPELL else 0)
    m.movie(x)
    seen = 0
    for _ in range(16):
        keep = m.save()
        m.dma_log(True)
        m.frame()
        hit = [d for d in m.dma_log(True) if not d[0] and d[4] == 255 and d[2] == 0x380]
        seen += bool(hit)
        if hit and seen == nth:
            m.load(keep)
            return keep, hit[0][1]
    return None, None


m = prepare.m = N64()
m.movie(e + [HOLD] * 5000)
while m.polls < first - 4:
    m.frame()
prepare.s0 = m.save()
print("start vi", m.vi, "polls", m.polls, "SPELL %08x" % SPELL, "PIF buffer", hex(PIF))


def go(keep, end, poke, vis=400):
    m.load(keep)
    row = end + 0x1FD808
    at = lambda a: 0xA0000000 | row + (a - 0x380 & 0xFFF)
    op = m.u8(at(0x380)) & 0x7F
    r1 = 2 * op
    if poke:
        px = {0x10 + r1: 0x0081,                             # handler: IMEM 0x080, microcode start
              0x30 + r1: 0x0036, 0x32 + r1: 0x7050,          # list pointer
              0x34 + r1: 0x0000, 0x36 + r1: 0x0008,          # list size
              0x10 + 0xFE: 0x0255,                           # handler for opcode 0x7F: SAVEBUFF after the count test
              0x362: 0x0801, 0x364: 0x0009,                  # out buffer, count
              0x802: 0x0017, 0x804: 0x0001}                  # data
        for a, v in px.items():
            m.w16(at(a), v)
    m.dma_log(True)
    t0, seen, w = m.u32(G), None, []
    log = []
    for n in range(vis):
        m.frame()
        if n < 2:
            log += m.dma_log(n < 1)
        if seen is None and m.u32(CRED):
            seen = n
    k = next((i for i, d in enumerate(log) if d[4] == 255 and not d[0]), len(log))
    after = [("W" if d[0] else "R", hex(d[1]), hex(d[2]), d[3] + 8) for d in log[k + 1:k + 4]]
    return dict(op=hex(op), pif="%08x %08x" % (m0[0], m0[1]), after=after, credits_at_vi=seen, timer=(t0, m.u32(G)), level=m.s16(sym("gCurrLevelNum")),
                act="%08x" % m.u32(sym("gMarioStates") + 12))


import sys  # noqa: E402

NTH = int(sys.argv[1])                                       # which list-end read of the trigger to use (1 or 2)
for name, value in (("spell", SPELL), ("neutral, R held", 0)):
    for frm in range(first - 2, first + 3):
        keep, end = prepare(value, frm, NTH)
        if keep is None:
            print(name, "from poll", frm, "no such list-end read", flush=True)
            continue
        ram = m.rdram(PIF & 0x3FFFFF, 8)                     # controller buffer at the start of that video frame
        m0 = (int.from_bytes(ram[:4], "big"), int.from_bytes(ram[4:], "big"))
        for poke in (True, False):
            print(name, "from poll", frm, "list end", hex(end), "poked" if poke else "natural pixels", go(keep, end, poke), flush=True)