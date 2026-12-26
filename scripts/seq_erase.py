"""Known "erase file -1" menu glitch (Super Mario Wiki: Copy, empty file, Check Score, empty file, Erase, Yes), done by controller input only
from power-on, to see what kind of CPU exception it makes.

    python scripts/seq_erase.py <out prefix> [control]
"control" stops before the last click (cursor on YES, no A press). The cursor position is read from RAM to steer; nothing is written.
The input is saved as JSON; replay it blind with seq_menu.py replay.
"""
import json
import sys

import m64lib
from n64 import A, N64, START, pad
from seq_lib import fault

out, control = sys.argv[1], len(sys.argv) > 2
SEL, LAYER, CUR, CLICK, FILEI, MSG, TIMER, HOVER = (0x801A7D10, 0x801A7D14, 0x801A7D1C, 0x801A7D24, 0x801A7D2C, 0x801A7D34, 0x801A7D3C, 0x801A7D44)
BTN = 0x801B99F8   # sMainMenuButtons (scripts/cor_syms.py)
log = open(out + ".txt", "w")
m, rec = N64(), []


def say(*a):
    print(*a)
    print(*a, file=log, flush=True)


def step(b=0, x=0, y=0):
    """One poll with this input. False if the polls stop."""
    global rec
    p, n = m.polls, 0
    rec = rec[:p + 1] + [pad(b, x, y)] * 3   # exactly what the console is given, so the saved list replays
    m.movie(rec)
    while m.polls == p:
        m.frame()
        n += 1
        if n > 400:
            return False
    return True


def info():
    return (f"poll {m.polls} vi {m.vi} button {m.u8(SEL)} layer {m.u8(LAYER)} cursor {m.f32(CUR):.0f},{m.f32(CUR + 4):.0f} "
            f"file {m.u8(FILEI)} msg {m.u8(MSG)} timer {m.u32(TIMER)} hover {m.u8(HOVER)}")


def go(tx, ty):
    for _ in range(120):
        dx, dy = tx - m.f32(CUR), ty - m.f32(CUR + 4)
        if abs(dx) < 3 and abs(dy) < 3:
            return
        step(0, max(-80, min(80, int(dx * 4))), max(-80, min(80, int(dy * 4))))


def click(i, depth, name, wait):
    o = m.u32(BTN + 4 * i)
    x, y = int(m.f32(o + 0xA0)), int(m.f32(o + 0xA4))
    go(x * 160 / (52.4213 * depth), y * 120 / (52.4213 * .75 * depth))
    ok = step(A)
    for _ in range(wait):
        ok = ok and step()
    say("clicked", name, info(), "" if ok else "POLLS STOPPED " + fault(m))
    return ok


e = m64lib.load()[:120] + [0] * 4000   # START on the title screen at poll 117, then nothing
m.movie(e)
while not (all(0x8033D488 <= m.u32(BTN + 4 * i) < 0x80361158 for i in range(7)) and m.u8(SEL) == 255 and m.u8(FILEI) == 255) and m.polls < 1500:   # the movie's own title screen input
    m.frame()
rec = e[:m.polls]
for _ in range(60):
    step()
say("file select", info(), "word before the button table", f"{m.u32(BTN - 4):08x}")
click(5, 200, "COPY", 45)
click(14, 22, "copy: empty file A", 5)
click(19, 22, "copy: check score", 60)
click(7, 22, "score: empty file A", 5)
for k in range(3):   # until the erase menu is the current one
    if m.u8(SEL) != 6:
        click(13, 22, "score: erase", 60)
        say("score button state", m.u32(m.u32(BTN + 16) + 0xF4), "erase-icon state", m.u32(m.u32(BTN + 52) + 0xF4))
go(-5, 80)
step()
say("on YES", info())
ok = True
if not control:
    ok = step(A)
for _ in range(60):
    ok = ok and step()
say("END", info(), "alive" if ok else "CRASH " + fault(m), "RDRAM 0:", m.read(0x80000000, 16).hex())
json.dump(rec, open(out + ".json", "w"))
# blind replay in a fresh process (one console per process): python scripts/seq_menu.py replay <out>.json
