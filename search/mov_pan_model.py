"""Question A of H-0002: which movement gives camera-space x <= -79822 with the Fixed camera held (position frozen)?

Model: focus moves 0.8 of the way to Mario each frame (camera.c:2940-2950), camera at the origin, Mario starts there.
Checked against search/mov_force_vcutm.py (measured -80736 and -82370, model value printed below).
Mario runs n frames at speed V along e1, stands w frames, then runs k frames along e2 = e1 turned by `turn`.
"""
import math

NEED = 79822.0
PU = 65536.0


def xcam(n, w, turn, k):
    """camera-space x divided by V after the last frame (negative = left)."""
    mx = mz = fx = fz = 0.0
    a = math.radians(turn)
    for i in range(n + w + k):
        if i < n:
            mz += 1
        elif i >= n + w:
            mx += math.sin(a)
            mz += math.cos(a)
        fx += .8 * (mx - fx)
        fz += .8 * (mz - fz)
    r = math.hypot(fx, fz)
    return (mx * fz - mz * fx) / r if r else 0.0, (mx * fx + mz * fz) / r


if __name__ == "__main__":
    print("model for the emulator path, V 370728, 4 frames + 2 after a 90 deg turn:", round(370728 * xcam(4, 0, 90, 2)[0]))
    print("lowest |V| that reaches |x| >= 79822 (sign is the turn side), |z| >= 22000")
    for turn in (11.25, 22.5, 45, 90, 135):
        for w in (0, 8):
            row = []
            for n in (1, 2, 3, 4, 6, 10, 20):
                v, k = min((NEED / max(abs(xcam(n, w, turn, k)[0]), 1e-9), k) for k in range(1, 13))
                row.append(f"n={n}: {v / 1000:.0f}k (k={k})")
            print(f"turn {turn} wait {w}: " + ", ".join(row))
    print("speeds of whole PUs per quarter step:", {(a, b): round(4 * PU * math.hypot(a, b)) for a, b in
                                                    ((1, 0), (1, 1), (2, 0), (2, 1), (2, 2))})
    # one jump of one diagonal PU with the focus frozen: which view yaws work
    d = PU * math.sqrt(2)
    good = [y for y in range(3600) for a in (45,) if -d * math.sin(math.radians(a - y / 10)) <= -NEED
            and abs(d * math.cos(math.radians(a - y / 10))) >= 22000]
    print("frozen focus, 1 diagonal PU: view yaw within the usable windows for one diagonal:",
          len(good) / 10, "deg of 360; offsets from the displacement",
          sorted({round(abs(45 - y / 10), 1) for y in good})[::len(good) - 1 or 1][:1], "...")
