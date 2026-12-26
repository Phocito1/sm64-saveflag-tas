"""Seeded random play used by the rsp_*.py searches (kept here so that replays are exact)."""
import random


def moves(seed):
    """Seeded input: hold one stick direction and camera choice for 10 to 40 frames."""
    from n64 import A, B, Z, CU, CD, CL, CR, R
    rnd = random.Random(seed)
    while True:
        a, b = rnd.choice([(0, 80), (80, 0), (-80, 0), (0, -80), (60, 60), (-60, 60), (60, -60), (-60, -60), (0, 0)])
        btn = rnd.choice([0, 0, A, B, Z, CL, CR, CU, CD, R, A | Z])
        for i in range(rnd.randint(10, 40)):
            yield (btn if i % 12 < 4 else 0), a, b
