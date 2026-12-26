"""S-05 part 1: earliest headset menu. SEARCH: uses a save state at the file select (L2); the result is an input list that is replayed from power-on by su_trace.py.
    python scripts/su_menu.py            prints the earliest poll at which each click counts, writes runs/su/menu_fast.json"""
import json
import sys
import m64lib
from n64 import A, B, START, sym
from tas import Tas

t = Tas()
plain = m64lib.load()
PRE = int(sys.argv[1]) if len(sys.argv) > 1 else 135
for v in plain[:PRE]:
    t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
cur = None
S0 = t.save()
from to_castle import find_cursor  # noqa: E402


def cursor():
    return t.m.f32(cur), t.m.f32(cur + 4)


# first poll that moves the cursor
for i in range(12):
    t.step(0, 127, 0x80 if False else 0)
    c = cur or find_cursor(t)
    if c and not cur:
        cur = c
        print("cursor found", hex(c), t.info(), cursor())
    elif 0:
        print(len(t.log), cursor())
t.load(S0)
BTN = [A, B, START]


def play(first, cl2, cl3, limit=90, show=False):
    """Stick right/down from poll `first`; click 1 at first+11; click 2, 3 at the given polls. -> (sound poll, castle poll, log)"""
    t.load(S0)
    snd = None
    x, y = -94, 46
    for p in range(PRE + 1, PRE + limit):
        b = sx = sy = 0
        if p >= first and p < first + 12:
            sx, sy = 127, (-128 if p >= first + 6 and p < first + 11 else 0)
        elif p > first + 11 and p < cl2 + 1:
            sy = 120 if p in (first + 12, first + 13) else 0      # back up to y -4
        elif p > cl2:
            sx = -128 if p <= cl2 + 11 else 0
            sy = 120 if p <= cl2 + 3 else 0
        if p == first + 11:
            b = A
        if p == cl2:
            b = B if cl2 - (first + 11) < 2 else A
        if p == cl3:
            b = A
        t.step(b, sx, sy)
        if show:
            print(p, f"{t.log[-1]:08x}", cursor(), "snd", t.sound_mode, "lvl", t.level, "vi", t.m.vi)
        if snd is None and t.sound_mode:
            snd = p
        if t.level == 16:
            return snd, p, list(t.log)
    return snd, None, list(t.log)


best = None
F = None
for first in range(PRE + 1, 137):
    for cl2 in range(first + 12, first + 40):
        s, c, _ = play(first, cl2, 10 ** 6, cl2 - PRE + 5)
        if s:
            print("first", first, "click 1", first + 11, "click 2", cl2, "sound poll", s, flush=True)
            for cl3 in range(cl2 + 12, cl2 + 60):
                s, c, log = play(first, cl2, cl3, cl3 - PRE + 60)
                if c:
                    print("   click 3", cl3, "castle poll", c, "vi", t.m.vi, flush=True)
                    if best is None or c < best[0]:
                        best, F = (c, first, cl2, cl3), log
                    break
            break
print("BEST", best)
json.dump({"input": [f"{v:08x}" for v in F], "clicks": best, "note": "headset menu, S-05"}, open("runs/su/menu_fast.json", "w"))

