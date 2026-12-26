"""Random walks through the file select menus (input only after power-on; a save state only restarts the walk at the menu).

    python scripts/seq_menu.py <seed> <trials> <out.jsonl>     fuzz
    python scripts/seq_menu.py replay <file.json>              play a saved input list blind from power-on, report crash
Trial 0 is the control (no input). Reports crashes, any change of the save data blocks, file numbers outside 1-4, and copies of nothing.
"""
import json
import random
import sys
import time

import m64lib
from n64 import A, N64, START, pad, sym
from seq_lib import fault

SEL, LAYER, CUR, FILEI, MSG, HOVER, BTN = 0x801A7D10, 0x801A7D14, 0x801A7D1C, 0x801A7D2C, 0x801A7D34, 0x801A7D44, 0x801B99F8
SAVE, FNUM, LEVEL = sym("gSaveBuffer"), sym("gCurrSaveFileNum"), sym("gCurrLevelNum")
m = N64()
if sys.argv[1] == "replay":
    rec = json.load(open(sys.argv[2]))
    m.movie(rec + [0] * 200)
    last = still = 0
    while m.polls < len(rec) + 100 and still < 400:
        m.frame()
        still = still + 1 if m.polls == last else 0
        last = m.polls
    print("polls", m.polls, "vi", m.vi, "alive" if still < 400 else "CRASH " + fault(m), "save changed",
          m.read(SAVE, 0x1C0).strip(b"\0").hex()[:80] or "no")
    sys.exit()

seed, trials, out = int(sys.argv[1]), int(sys.argv[2]), open(sys.argv[3], "a")
rec = []


class Dead(Exception):
    pass


def step(b=0, x=0, y=0):
    global rec
    p, n = m.polls, 0
    rec = rec[:p + 1] + [pad(b, x, y)] * 3
    m.movie(rec)
    while m.polls == p:
        m.frame()
        n += 1
        if n > 400:
            raise Dead


def go(tx, ty):
    for _ in range(60):
        dx, dy = tx - m.f32(CUR), ty - m.f32(CUR + 4)
        if abs(dx) < 3 and abs(dy) < 3:
            return
        step(0, max(-80, min(80, int(dx * 4))), max(-80, min(80, int(dy * 4))))


GROUP = {4: range(7, 14), 5: range(14, 21), 6: range(21, 28), 28: range(29, 32), 255: [4, 4, 5, 5, 5, 6, 6, 6, 28, 0, 1]}
m.movie(m64lib.load()[:120] + [0] * 4000)
while not (all(0x8033D488 <= m.u32(BTN + 4 * i) < 0x80361158 for i in range(7)) and m.u8(SEL) == 255):
    m.frame()
rec = m64lib.load()[:120] + [0] * (m.polls - 120)
for _ in range(20):
    step()
state, rec0, save0 = m.save(), rec, m.read(SAVE, 0x200)
t0, count = time.time(), {}
for i in range(trials):
    rng = random.Random(f"{seed}/{i}")
    m.load(state)
    rec, seq, res, prompts = rec0, [], None, 0
    try:
        for _ in range(rng.randint(5, 16) if i else 0):
            if m.s16(LEVEL) not in (0, 1) or not 0x8033D488 <= m.u32(BTN) < 0x80361158:
                break
            sel = m.u8(SEL)
            if m.u8(MSG) == 1 and sel == 6 and rng.random() < .6 or rng.random() < .05:
                go(rng.choice([-5, -5, 45]), 80)
                seq.append(f"yes/no({m.u8(MSG)},{m.u8(FILEI)})")
                prompts += 1
            else:
                b = rng.choice(list(GROUP.get(sel, [4, 5, 6])))
                o, d = m.u32(BTN + 4 * b), 200 if b < 7 or b == 28 else 22
                x, y = (m.f32(o + k) if 0x8033D488 <= o < 0x80361158 else 0 for k in (0xA0, 0xA4))
                go(x * 160 / (52.4213 * d), y * 120 / (52.4213 * .75 * d))
                seq.append(b)
            step(rng.choice([A, A, START]))
            for _ in range(rng.choice([1, 4, 12, 35, 45, 60, 60])):
                step()
        for _ in range(60):
            step()
    except Dead:
        res = "CRASH " + fault(m)
    new = m.read(SAVE, 0x1C0) != save0[:0x1C0]
    if res or new or not 0 <= m.s16(FNUM) <= 4 or i == 0:
        json.dump(rec, open(f"{sys.argv[3]}.{i}.json", "w"))
        print(json.dumps(dict(i=i, res=res, save=new, file=m.s16(FNUM), level=m.s16(LEVEL), seq=seq, polls=m.polls)), file=out, flush=True)
    count[res or "alive"] = count.get(res or "alive", 0) + 1
    count["prompts"] = count.get("prompts", 0) + prompts
print(json.dumps(dict(end=True, trials=trials, sec=round(time.time() - t0), count=count)), file=out, flush=True)
