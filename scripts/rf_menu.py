"""S-12: heads = variants of the headset menu of S-05 (runs/su/menu_fast.json) in front of the published movie. make(seed, i) -> full input list, movie poll = poll - 53. Pure input, no emulator."""
import json, pathlib, random
import m64lib
from n64 import A, B, L as BL, R as BR, CU, CD, CL, CR, DU, DD, DL, DR
ROOT = pathlib.Path(__file__).resolve().parents[1]
MENU = [int(v, 16) for v in json.load(open(ROOT / "runs/su/menu_fast.json"))["input"]]
MOVIE = m64lib.load()
P0 = 95


def make(seed, i):
    e = MENU[:214] + MOVIE[161:]
    if not i:
        return e
    r = random.Random(f"{seed}.{i}")
    free = [BL, BR, CU, CD, CL, CR, DU, DD, DL, DR, B]
    for a, b, p in ((P0 + 1, 116, r.choice((0, 0, .1, .3))), (118, 134, r.choice((0, .1, .3))), (190, 213, r.choice((0, 0, .1, .3)))):
        for q in range(a, b):
            if r.random() < p:
                e[q] |= r.choice(free) << 16
    if r.random() < .5:                                       # stick on the title screen moves the hand on the face, in the file select nothing yet
        a = r.randint(P0 + 1, 112)
        v = (r.randint(-127, 127) & 255) << 8 | r.randint(-127, 127) & 255
        for q in range(a, min(116, a + r.randint(1, 15))):
            e[q] |= v
    if r.random() < .3:
        q = r.randint(P0 + 1, 110)
        for x in range(q, r.randint(q, 114) + 1):
            e[x] |= A << 16
    if r.random() < .5:
        a = r.randint(118, 131)
        v = (r.randint(-127, 127) & 255) << 8 | r.randint(-127, 127) & 255
        for q in range(a, r.randint(a, 134) + 1):
            e[q] |= v
    return e


