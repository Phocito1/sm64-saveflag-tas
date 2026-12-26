"""RESEARCH ONLY (L2: framebuffer pixels poked, save state). Can the raw controller data be the RSP's command list?

    python scripts/imm_padmix.py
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
    for k in range(frm, frm + 1):
        x[k] = value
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


def go(keep, end, poke, vis=400, pif=None):
    m.load(keep)
    if pif is not None:
        m.w32(0xA0000000 | PIF & 0x3FFFFF | 4, pif)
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


base = first - 1                                             # the poll whose value is in the buffer at the second list-end read
print("movie values around it", {k: "%08x" % (e + [HOLD] * 9)[k] for k in range(base - 3, base + 4)})
was = (e + [HOLD] * 9)[base]
tests = {"unchanged": was, "full 0033B250": SPELL, "buttons only": SPELL & 0xFFFF0000 | was & 0xFFFF, "stick only": was & 0xFFFF0000 | SPELL & 0xFFFF,
         "R and stick": 0x0010B250, "R C-left stick": 0x0012B250, "R C-right stick": 0x0011B250, "R L stick": 0x0030B250, "R, stick y": 0x00100050,
         "R, stick x": 0x0010B200}
for name, v in tests.items():
    keep, end = prepare(v, base, 2)
    if keep is None:
        print(name, "%08x" % v, "second list-end read gone", flush=True)
        continue
    ram = m.rdram(PIF & 0x3FFFFF, 8)
    m0 = (int.from_bytes(ram[:4], "big"), int.from_bytes(ram[4:], "big"))
    print(name, "%08x" % v, "list end", hex(end), go(keep, end, True), flush=True)
keep, end = prepare(was, base, 2)
ram = m.rdram(PIF & 0x3FFFFF, 8)
m0 = (int.from_bytes(ram[:4], "big"), int.from_bytes(ram[4:], "big"))
print("FORCED controller word 0033B250 in RAM, poked pixels", go(keep, end, True, 600, SPELL), flush=True)
print("FORCED controller word 0033B250 in RAM, natural pixels", go(keep, end, False, 600, SPELL), flush=True)