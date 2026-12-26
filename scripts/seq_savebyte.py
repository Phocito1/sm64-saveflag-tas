"""RESEARCH ONLY (forced bytes, L2). Overwrite part of save file A in RDRAM while Mario is in VCUtM, leave by Exit Course, then
play the movie's own lobby-to-credits input. Shows what a junk write into gSaveBuffer would be worth.

    python scripts/seq_savebyte.py <none | flags hex | rnd:SEED:LEN> <out.txt> [input shift]
Input: US 1 Key movie up to poll 2134 (its own pause in VCUtM), Exit Course, then the movie from the lobby (poll 5107).
"rnd" writes LEN random bytes from 0x80207700, like an uncontrolled DMA.
"""
import math
import random
import sys

import rsp_vk
from n64 import A, N64, START, pad
from seq_lib import M, S, SAVE, base_entries, fault

value, out = sys.argv[1], sys.argv[2]
shift = int(sys.argv[3]) if len(sys.argv) > 3 else 0
log = open(out, "w")
e = base_entries()
m = N64()
m.movie(e)
while m.polls < 2120:
    m.frame()


def say(tag):
    print(f"{tag} vi {m.vi} poll {m.polls} {S(m)}", file=log, flush=True)


if value != "none":
    if value.startswith("rnd"):
        _, seed, n = value.split(":")
        data = random.Random(int(seed)).randbytes(int(n))
        at = SAVE
    else:
        data, at = int(value, 16).to_bytes(4, "big"), SAVE + 8
    for i, b in enumerate(data):
        m.w8(0xA0000000 | (at + i & 0x1FFFFFFF), b)
    say("WROTE " + data.hex())
tail = e[:2136] + [0] * 2 + [pad(A)] + [0] * 400
m.movie(tail)
while m.polls < len(tail) and S(m).level != 6:
    m.frame()
say("LOBBY LOAD")
while S(m).mode:
    m.frame()
say("LOBBY")


def steer(x, z, stop, limit=400):
    """Closed-loop walk to (x, z) with stick only, until stop(sample)."""
    for _ in range(limit):
        p = m.polls
        while m.polls == p:
            m.frame()
        s = S(m)
        if stop(s):
            return True
        cam = m.u32(m.u32(M + 0x90) + 0x24)
        a = math.atan2(x - m.f32(M + 0x3C), z - m.f32(M + 0x44)) - m.s16(cam + 2) * math.pi / 32768
        # intendedYaw = atan2s(-stickY, stickX) + camera yaw (mario.c update_mario_joystick_inputs)
        m.pad(0, round(80 * math.sin(a)), round(-80 * math.cos(a)))
    return False


m.pad(0)
print("reached the bottom step", steer(-1024, 250, lambda s: m.f32(M + 0x44) < 300), file=log)
steer(-1024, -900, lambda s: s.dialog >= 0 or s.action in (0x132E, 0x1320, 0x131F) or s.area == 2)
say("AT THE UPSTAIRS KEY DOOR")
m.pad(0)
end = m.vi + 1500
while m.vi < end and S(m).area != 2:
    m.frame()
say("SECOND FLOOR" if S(m).area == 2 else "DOOR DID NOT OPEN")
if S(m).area != 2:
    sys.exit()
if len(sys.argv) > 4:
    sys.exit()
while S(m).action != 0x0C400201:  # tap A through the "welcome" text that the movie saw earlier, then wait for control
    p = m.polls
    m.pad(A if p % 4 == 0 and S(m).dialog >= 0 else 0)
    while m.polls == p:
        m.frame()
say("CONTROL")
start = m.polls - (5382 + shift)
m.movie([0] * m.polls + e[m.polls - start:] + [0] * 3000)
prev, end = None, m.vi + 7600
last, still = m.polls, 0
while m.vi < end and still < 500:
    m.frame()
    still = still + 1 if m.polls == last else 0
    last = m.polls
    s = S(m)
    k = (s.level, s.area, s.mode, s.dialog, s.flags, s.credits, s.type)
    if k != prev:
        say("step")
        prev = k
    if s.credits:
        break
say("END " + (fault(m) if still else ""))
w, h, px = m.image()
rsp_vk.png(out + ".png", w, h, bytes(px[i + k] for i in range(0, len(px), 4) for k in (2, 1, 0)))
