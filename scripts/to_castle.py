"""Power-on to first control in Castle Grounds, optionally with headset sound selected. Not optimized.

    python scripts/to_castle.py [--stereo] [--save runs/name.json]
"""
import sys
import time

from n64 import A, START, sym
from tas import Tas

ACT_INTRO_CUTSCENE = 0x04001301
HEADSET = 1  # gSoundMode value (SOUND_MODE_HEADSET in src/audio/external.h)


def move(t, dx, dy):
    """Move the file-select cursor. It moves stick/8 (truncated) units per frame, at most 15."""
    while dx or dy:
        sx = max(-15, min(15, dx))
        sy = max(-15, min(15, dy))
        t.step(0, sx * 8, sy * 8)
        dx -= sx
        dy -= sy


def mash(t, cond, button, limit=300):
    for i in range(limit):
        if cond():
            return
        t.step(button if i % 2 == 0 else 0)
    raise RuntimeError("mash limit reached: " + t.info())


def find_cursor(t):
    """sCursorPos is static. The game starts it at (-94, 46) for file A (file_select.c)."""
    for a in range(0x801A7D10, 0x801A7F40, 4):
        if (t.m.f32(a), t.m.f32(a + 4)) == (-94.0, 46.0):
            return a
    return None


def run(t, headset=True, say=lambda s: None):
    # Start is accepted once on the title screen. Stop pressing before the menu loads so the cursor,
    # which starts on file A, does not pick the file.
    mash(t, lambda: len(t.log) >= 120, START)
    t.until(find_cursor, limit=200)
    cursor = find_cursor(t)
    say("file select " + t.info())
    if headset:
        move(t, 180, -90)
        t.step(A)
        move(t, 0, 45)
        mash(t, lambda: t.sound_mode == HEADSET, A, 120)
        say(f"sound mode {t.sound_mode} " + t.info())
        move(t, -180, 45)
    mash(t, lambda: t.level == 16, A, 200)
    say("castle grounds loading " + t.info())
    return t


if __name__ == "__main__":
    t0 = time.time()
    t = Tas()
    run(t, "--stereo" not in sys.argv, lambda s: print(s, flush=True))
    # Lakitu's text: A/B/Start advance it. Log what the intro does.
    last = None
    i = 0
    while i < 1500 and (t.action == ACT_INTRO_CUTSCENE or t.action == 0 or i < 5):
        t.step(A if i % 2 == 0 else 0)
        i += 1
    print("first other action", t.info())
    if "--save" in sys.argv:
        t.save_movie(sys.argv[sys.argv.index("--save") + 1], note=__doc__.splitlines()[0])
    print(f"{time.time() - t0:.1f}s")
