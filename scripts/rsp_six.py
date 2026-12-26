"""RESEARCH ONLY (six pixels poked, L2). How far is a natural, surviving trigger from the ending, counted in pixels?

Replays an input-only movie from power-on with real pictures, saves the state one video frame before the list-end read, pokes six
pixels of framebuffer 1 (handler, two address pixels, three data pixels) and lets the unmodified microcode and game run on.
    python scripts/rsp_six.py <movie.json> <first poll> [video frames to watch]
"""
import sys

import rsp_vk
from n64 import N64, sym
from tas import Tas

SHIFT, R = 59, 0x00100000
movie, first = sys.argv[1], int(sys.argv[2])
watch = int(sys.argv[3]) if len(sys.argv) > 3 else 500
e = Tas.load_movie(movie)
m = N64()
m.movie(e + [R] * 4000)
while m.polls < first + SHIFT:
    m.frame()
m.dma_log(True)
while True:
    s = m.save()
    m.frame()
    hit = [x for x in m.dma_log(True) if x[4] == 255 and x[2] == 0x380]
    if hit:
        break
row = hit[0][1] + 255 * (hit[0][3] + 8 + hit[0][5])
CRED, OP = sym("gCurrCreditsEntry"), 0x8033B250


def off(dmem): return (dmem - 0x380) & 0xFFF


def run(name, pokes, png=None):
    m.load(s)
    op = m.rdram(row, 1)[0] & 0x7F
    old = {}
    for a, v in [(row + (0xC90 + 2 * op if d == "handler" else off(d)), v) for d, v in pokes]:
        old[a] = m.rdram(a & ~3, 4)[a & 2:][:2].hex()
        w = int.from_bytes(m.rdram(a & ~3, 4), "big")
        w = w & 0xFFFF0000 | v if a & 2 else w & 0xFFFF | v << 16
        m.w32(0xA0000000 | a & ~3, w)
    m.dma_log(True)
    wr, start, cred, frozen, last, longs = [], m.u32(sym("gGlobalTimer")), None, 0, -1, 0
    for v in range(watch):
        m.frame()
        for x in m.dma_log(True):
            longs += x[4] > 0
            if x[0] and x[1] >> 5 == 0x33B250 >> 5:
                wr.append((v, hex(x[1]), hex(x[2]), x[3] + 8, m.rdram(0x33B250, 16).hex()))
        c = m.u32(CRED)
        if c and cred is None:
            cred = v
        t = m.u32(sym("gGlobalTimer"))
        frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 40:
            break
    print(f"{name}: pixels {[(hex(a), (a - 0x3B5000) // 640, (a - 0x3B5000) % 640 // 2, o) for a, o in old.items()]} RSP writes there {wr[:2]} "
          f"credits entry set at +{cred} timer +{last - start} frozen {frozen} level {m.s16(sym('gCurrLevelNum'))} "
          f"action {m.u32(sym('gMarioStates') + 12):08x} long {longs}", flush=True)
    if png:
        w, h, img = m.image()
        rgb = bytearray()
        for i in range(0, len(img), 4):
            rgb += bytes((img[i + 2], img[i + 1], img[i]))
        rsp_vk.png(png, w, h, bytes(rgb))


print("list end", hex(hit[0][1]), "row", hex(row))
run("control", [])
for t in range(0xAD4, 0xB18, 4):
    run(f"handler {t:03x}", [("handler", t | 1), (0xFD0, 0x0033), (0xFD2, 0xB251), (0xF90, 0x0001), (0xF92, 0x0017), (0xF94, 0x0001)],
        f"C:/data/N64/runs/rsp_pictures/six_{t:03x}.png")
run("handler b0c, five pixels (data pixel left as drawn)", [("handler", 0xB0D), (0xFD0, 0x0033), (0xFD2, 0xB251), (0xF90, 0x0001), (0xF94, 0x0001)])
