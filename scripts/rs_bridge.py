"""S-02: over the lawn, along the bridge rail (|x| 544 to 553, outside the box of the Lakitu text) and into the front door. Staged random search.
    python scripts/rs_bridge.py <state> <seed> <seconds> <out state> [side -1 west, 1 east]
Source of the box: external/sm64/src/game/behaviors/camera_lakitu.inc.c:31-34 (-544 < x < 545, y > 800, -2000 < z < -177, Mario on the ground)."""
import sys, time
from rs_lib import *
from rs_dry import stage

DOOR = (0x1320, 0x1321)
TALK = 0x20001306
KNOCK = (0x010208B0, 0x010208B4, 0x010208B6, 0x02020467, 0x00020460, 0x00020461, 0x00020462, 0x00020463, 0x00020464)


def frames_to(p, y):
    """Polls until a long jump comes down to height y."""
    h, vy = p.y, p.vy
    for n in range(1, 90):
        h += vy; vy -= 2
        if vy < 0 and h <= y: return n
    return 90


def air_stick(p, tx, ty):
    """Side steering in the air (mario_actions_airborne.c, update_air_without_turn: up to 10 units per poll) so that Mario lands at x = tx."""
    n = frames_to(p, ty)
    f = p.yaw * math.pi / 32768
    side = ((tx - p.x) / n - p.v * math.sin(f)) / (math.cos(f) or 1e-6)
    d = math.asin(max(-1, min(1, side / 10)))
    return p.stick(p.yaw + round(d * 32768 / math.pi))


def off_fence(p, s, hold, yaw, dive):
    """From the sloped fence top on the moat rim (type 118) onto the lawn with a hop at once: sliding on the fence costs all speed (about 45 polls)."""
    p.step(A if fresh(p, A) else 0, *p.stick(yaw))
    if grounded(p): p.step(A, *p.stick(yaw))
    if grounded(p): return False
    for i in range(70):
        if grounded(p): return p.y < 560 and p.act != LEDGE and not p.act & 0x20000
        b = A if i < hold else B if i == hold + 1 and dive and p.v > 28 else 0
        if p.act == 0x0188088A: b = 0
        p.step(b, *p.stick(yaw))
    return False


def lawn(p, s, wx, wz, px, pz, room, dirz, lead=1700, hold=-1, yaw=0, dive=0, lim=170):
    """Along the lawn over (wx, wz) to the take-off place (px, pz), then turn towards the door and long jump. hold < 0: no hop off the fence first."""
    phase = 0
    if hold >= 0 and not off_fence(p, s, hold, yaw, dive): return False
    for i in range(lim):
        a = p.act
        if a == TALK or a in KNOCK or p.y < 200 or a & 0x2000: return False
        if phase == 0 and (p.x - s * wx) * -s > -60: phase = 1
        if phase == 1 and p.dist(s * px, pz) < room and grounded(p): phase = 2
        if phase == 1 and (p.x - s * px) * -s > 0: phase = 2
        if phase < 2:
            tx, tz = (s * wx, wz) if phase == 0 else (s * px, pz)
            want = p.aim(tx, tz); off = abs(cs16(want - p.yaw)); b = 0
            far = p.dist(s * px, pz) > lead if phase else True
            if a == JLAND or a == DJLAND or a == FFLAND: b = 0
            elif a == LJ_LAND: b = (Z | (A if fresh(p, A) else 0)) if far and off < 0x1000 else 0
            elif a == LJ: b = Z if far else 0
            elif far: b = lj_buttons(p, off)
            elif a == CSLIDE: b = Z | A
            elif a in (0x00880456, 0x00000386, 0x00880453): b = A if fresh(p, A) else 0      # dive slide: roll out
            p.step(b, *p.stick(want)); continue
        want = p.aim(s * 76, dirz); off = abs(cs16(want - p.yaw))
        if a == LJ: return p.vy > 20
        b = 0
        if a == WALK and off < 0x500: b = Z
        elif a == CSLIDE: b = Z | (A if fresh(p, A) else 0)
        p.step(b, *p.stick(want))
    return False


def rail(p, s, xr, xd):
    """First long jump comes down on the rail outside the box, the second one in front of the door."""
    for i in range(45):
        if grounded(p): break
        p.step(Z, *air_stick(p, s * xr, 957.5))
    if p.act != LJ_LAND or p.y < 930: return False
    p.step(Z | A, *p.stick(p.yaw))
    if p.act != LJ: return False
    for i in range(60):
        a = p.act
        if a in DOOR: return True
        if a == TALK or a in KNOCK: return False
        if a == LJ: p.step(0, *air_stick(p, s * xd, 805))
        else: p.step(0, *p.stick(p.aim(s * 76, -3180)))
    return False


if __name__ == "__main__":
    st, seed, secs, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    s = int(sys.argv[5]) if len(sys.argv) > 5 else -1
    n64.DLL = PLAIN
    p = Play().undump(st); t0 = p.m.polls
    S = [(0, [], p.save())]
    S = stage(p, "lawn", S, lambda r: (s, r.randint(1700, 2200), r.randint(-60, 250), r.randint(680, 1000), r.randint(0, 420), r.randint(40, 320), r.randint(-3600, -2300), r.randint(600, 1800),
              r.choice((0, 0, 1, 2, 4, 8, 14)) if s < 0 else -1, r.randint(0x1000, 0x4000), r.choice((0, 0, 1))),
              lawn, lambda q: q.m.polls + (q.z + 3100) / 46 + abs(q.x - s * 700) / 100, secs * 2, 40, seed)
    S = stage(p, "rail", S, lambda r: (s, r.choice((547, 548.5, 550)), r.choice((60, 100, 76, 200, 140))), rail, lambda q: q.m.polls, secs, 4, seed)
    p.load(S[0][2]); p.dump(out)
    print("best", S[0][0] - t0, S[0][1], p.info())
