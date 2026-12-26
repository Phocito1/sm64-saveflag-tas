"""S-11: world-direction form of v3's fight input. Angle convention from mario.c update_mario_joystick_inputs."""
from ss_shift import *
import math
CAMP = sym("gCurrentArea")
def cam(m): return m.s16(m.u32(m.u32(CAMP) + 0x24) + 2)
def sx(v): return (v & 255 ^ 128) - 128
def dead(v): return 0 if -8 < v < 8 else v + 6 if v < 0 else v - 6
def polar(w):
    x, y = dead(sx(w >> 8)), dead(sx(w)); g = min(64.0, math.hypot(x, y)); return g, int(math.atan2(x, -y) * 32768 / math.pi)
def stick(g, a):
    """raw stick for game magnitude g (0-64) and angle a (after camera)"""
    if g < 1: return 0
    r = a * math.pi / 32768; k = g if g < 63 else 74
    f = lambda v: 0 if abs(v) < 2 else round(v + (6 if v > 0 else -6))
    return (f(k * math.sin(r)) & 255) << 8 | f(-k * math.cos(r)) & 255
def world(m, lst, a, b):
    """(buttons, magnitude, world angle) for polls a..b of a list being played by m (m stands before poll a)"""
    out = []
    while m.polls < b:
        n = m.polls; y = cam(m); m.frame()
        if m.polls > n and n >= a: g, t = polar(lst[n]); out.append((lst[n] >> 16, g, (t + y) & 0xFFFF))
    return out
def conv(w, yaw): return w[0] << 16 | stick(w[1], w[2] - yaw)
if __name__ == "__main__":
    m = N64(); m.load(s); m.movie(e); m.frame(9270 - m.vi); err = []
    n = m.polls
    while m.polls < CTL + 60:
        n, y = m.polls, cam(m); m.frame()
        if m.polls > n: g, t = polar(e[n]); err.append((n - CTL, round(g), (t + y & 0xFFFF), m.u16(G + 0x24), round(m.f32(G + 0x20), 1)))
    for x in err[-62:]: print(*x)
    m.load(s); m.movie(e); m.frame(9270 - m.vi); W = world(m, e, m.polls, 5257); json.dump(dict(start=5257 - len(W), w=W), open(O / "world.json", "w")); print(len(W))
