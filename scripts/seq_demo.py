"""Input only. Leave the title screen alone, let all attract demos run, and log whether anything reaches the save files or the warp state.

    python scripts/seq_demo.py <number of demos> <out.txt>
No buttons are pressed at all. Logged: level changes, any change of the save buffer, new values of the play mode and warp op.
"""
import sys

from n64 import N64, sym

count, out = int(sys.argv[1]), open(sys.argv[2], "w")
SAVE, LV, DEMO, LIST, T = (sym(s) for s in ("gSaveBuffer", "gCurrLevelNum", "gCurrDemoInput", "gDemoInputListID", "gGlobalTimer"))
MODE, OP = 0x8033B238, 0x8033B252
m = N64()


def say(*a):
    print(f"vi {m.vi} timer {m.u32(T)}", *a, file=out, flush=True)


save = level = demo = None
seen, demos = set(), 0
while demos <= count and m.vi < 60000:
    m.frame()
    lv, d, s = m.s16(LV), m.u32(DEMO), m.read(SAVE, 0x200)
    if s != save:
        if save is not None:
            say("SAVE BUFFER CHANGED at", [f"{i:03x}:{save[i]:02x}>{s[i]:02x}" for i in range(0x200) if s[i] != save[i]][:24],
                "level", lv, "demo", hex(d), "flags A", s[8:12].hex())
        save = s
    if (d != 0) != bool(demo):
        demos += d != 0
        say("demo pointer", hex(d), "list id", m.u16(LIST), "level", lv)
    demo = d
    if lv != level:
        say("level", lv)
        level = lv
    k = (lv, d != 0, m.s16(MODE), m.s16(OP))
    if k not in seen:
        seen.add(k)
        say("new (level, demo, play mode, warp op)", k)
say("END flags A", m.read(SAVE + 8, 4).hex())
