"""Search controller inputs that make a sound play while Mario is far to the left of the camera, in headset mode.

    python search/moat_left.py <seed> <seconds> <out.jsonl> [first_poll last_poll horizon_poll]
Goal: a note with pan <= -0.1 (camera-space x <= -79200, |z| >= 22000, with a Mario sound active).
Plays the headset splice of the US 1 Key movie and saves a state at each poll in the range (search only). Each trial
changes the inputs from a random poll on; R stays held so the camera stays in the real map. Positions that qualify are
rerun with the CPU interpreter to read the pans the game really uses. Hits are full input tails, to be replayed from
power-on with verify/natural_pan.py.
"""
import json
import math
import pathlib
import random
import struct
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import A, B, Z, N64, pad, sym  # noqa: E402

seed, seconds, out = int(sys.argv[1]), float(sys.argv[2]), open(sys.argv[3], "a")
lo, hi, horizon = (int(v) for v in sys.argv[4:7]) if len(sys.argv) > 6 else (2404, 2422, 2436)
SHIFT, R = 59, 0x00100000
rng = random.Random(seed)
movie = m64lib.headset()
m = N64()
m.movie(movie)
states = {}
for p in range(lo, hi + 1):
    while m.polls < p + SHIFT:
        m.frame()
    states[p] = m.save()
M, TIMER, OBJ, PAN = sym("gMarioStates"), sym("gGlobalTimer"), sym("gMarioObject"), sym("note_set_vel_pan_reverb")


def random_tail(first):
    tail = []
    aim = rng.random() * 2 * math.pi
    while len(tail) < horizon - first:
        n = rng.choice((1, 1, 1, 2, 3, 5))
        if rng.random() < .6:
            ang = aim
        else:
            ang = aim = rng.random() * 2 * math.pi
        mag = rng.choice((0, 128, 128, 128, 60))
        x, y = (max(-128, min(127, round(mag * f(ang)))) for f in (math.cos, math.sin))
        v = pad(rng.choice((0, 0, A, A, A, B, Z, Z | A)), x, y) | R
        tail += [v if j == 0 or rng.random() < .5 else v & 0x3FFFFFFF for j in range(n)]
    return tail[:horizon - first]


def play(first, tail, check):
    e = movie[:first + SHIFT] + tail
    m.load(states[first])
    m.recompiler(cpu=not check, rsp=True)
    m.movie(e)
    pans = []
    m.on_cpu([PAN] if check else [], (lambda pc: pans.append(m.reg(6) & 0xFFFFFFFF)) if check else None)
    low, at, frozen, last, bad = 0.0, None, 0, -1, None
    while m.polls < horizon + SHIFT and frozen < 12:
        p = m.polls
        m.frame()
        t = m.u32(TIMER)
        frozen = frozen + 1 if t == last else 0
        last = t
        if check and bad is None:
            v = [struct.unpack(">f", struct.pack(">I", x))[0] for x in pans]
            if v and min(v) <= -0.1:
                bad = (m.polls - SHIFT, round(min(v), 3))
            pans.clear()
        if m.polls == p:
            continue
        o = m.u32(OBJ)
        x, z = m.f32(o + 0x54), m.f32(o + 0x5C)
        if abs(z) >= 22000 and x < low:
            low, at = x, (m.polls - SHIFT, round(x), round(z), f"{m.u32(M + 12):08x}")
    return low, at, frozen, bad


trials = left = hits = 0
best = 0.0
t0 = time.time()
while time.time() - t0 < seconds:
    trials += 1
    first = rng.randint(lo, hi)
    tail = random_tail(first)
    low, at, frozen, _ = play(first, tail, False)
    best = min(best, low)
    if low <= -79200:
        left += 1
        _, _, frozen, bad = play(first, tail, True)
        hits += bad is not None
        print(json.dumps(dict(seed=seed, trial=trials, first=first, at=at, frozen=frozen, bad_pan=bad,
                              tail=[f"{v:08x}" for v in tail])), file=out, flush=True)
print(f"seed {seed} trials {trials} left {left} bad-pan hits {hits} best x {best:.0f}", flush=True)
