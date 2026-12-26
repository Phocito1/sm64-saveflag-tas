"""S-02: from the upstairs key door to the entry of Bowser in the Sky with 50 or more stars. Staged random search, building only (save states).
    python scripts/rs_up.py <state at the key door> <seed> <seconds> <out state> <stars>
Under 50 stars the published movie's own input is used unchanged (rs_finish.py): it needs the text of the 50 star door to turn its speed around.
With 50 or more stars that door has no text. Route here: the movie's backwards long jumps, past the 50 star door in a landing action (star doors only react to
walking: external/sm64/src/game/interaction.c, interact_door), climb the tower, open the 70 star door. That door opens for ANY star count: under 70 stars Mario reads
the text, turns idle while he still touches it, and interact_door lets him in. Then backwards long jumps up the stairs. Under 70 stars they are endless: a strip at
z 905 to 1059 moves Mario back (level_update.c, check_instant_warp), but it is only 154 units wide and is tested once per poll, so more speed than that steps over it."""
import sys
from rs_lib import *
from rs_dry import stage
from route_play import MV

TEXT, STARDOOR = 0x20001305, 0x1331
FALL = (0x010208B0, 0x010208B4, 0x010208B6, 0x02020467, 0x00020467, 0x00020462, 0x00020460)


def corridor(p):
    for i in range(400):
        if p.area == 2: break
        p.step(A if p.act == TEXT and i % 3 == 0 else 0, *(p.stick(p.aim(-950, -1300)) if p.act == WALK else (0, 0)))
    if p.area != 2: return False
    for v in MV[5401:5561]: p.step(v >> 16, v >> 8 & 255, v & 255)
    p.step(A, *[MV[5561] >> s & 255 for s in (8, 0)])
    for i in range(12):
        if p.z > 4850 or p.act == TEXT or p.act == STARDOOR: break
        p.step(0)
    return p.z > 4850 and p.act not in (TEXT, STARDOOR)


def climb(p, wait, xj, hold, x1, z1, x2, z2, x3, z3, side):
    """2253 -> 2765 -> 2970 -> 3174, a jump on every landing."""
    for i in range(wait): p.step(0)
    air = 0
    for i in range(170):
        a = p.act; g = grounded(p)
        if a in (TEXT, STARDOOR) or a in FALL: return False
        if g and p.y > 3170: return True
        t = (x1, z1) if p.y < 2700 else (x2, z2) if p.y < 2965 else (x3, z3)
        if a == LEDGE: b = A if fresh(p, A) else 0
        elif g:
            air = 0; b = A if fresh(p, A) and (abs(p.x) > xj or p.y > 2700) else 0
        else: air += 1; b = A if air < hold else 0
        p.step(b, side * 0 + p.stick(p.aim(side * t[0], t[1]))[0], p.stick(p.aim(side * t[0], t[1]))[1])
    return False


def door(p, wx, wz, dx, lj):
    """To the 70 star door and through it, with the text under 70 stars."""
    seen = 0
    for i in range(420):
        a = p.act
        if a == STARDOOR: seen = 1
        if seen and a == IDLE: return p.z < 3700
        if a in FALL: return False
        if a == TEXT: p.step((A if fresh(p, A) else B)); continue
        if a == STARDOOR or a == IDLE and i > 60 and not seen: p.step(0); continue
        if i > 90 and not seen and a == WALK: return False
        t = (wx, wz) if p.z > wz + 60 else (dx, 3600)
        p.step(0, *p.stick(p.aim(*t)))
    return False


def blj(p, nw, nz, yaw, back, zs, zj, h, zb, lim=2.9):
    """From standing: two or three steps back to the door, long jump, stick back; then backwards long jumps up the stairs until z < zs; into the hole."""
    south = yaw
    for i in range(nw): p.step(0, *p.stick(south))
    for i in range(nz): p.step(Z, *p.stick(south))
    p.step(Z | A, *p.stick(south))
    if p.act != LJ: return False
    air = 0; n = 0; done = False
    for i in range(260):
        a = p.act; g = grounded(p)
        if a == 0x1300: return p.y > 4700 and p.z < -3000
        if a == STARDOOR or a == TEXT or p.y < 3100 or p.z < 2500 and not -400 < p.x < -10 and p.z > -1000: return False
        if not done and p.z < zs and p.v < 0: done = True
        if not done:
            if p.v > 20: return False
            if n > 1 and a == WALK or i > 150: return False
            if a == LJ_LAND:                                      # stairs: steps 51.18 deep and 25.6 high, edges at z -1091 + 51.18 k (read from the collision data)
                q = abs(p.v) * 1.5 / 4                            # way per quarter step after the jump; Mario rises 7.5 per quarter step
                near = p.z > 2600 or abs(p.v) > 60 or (p.z + 1091) % 51.18 < lim * q or p.m.u16(M + 0x1A) >= 4
                b = Z | (A if near and fresh(p, A) else 0); n += b >> 15 & 1
            elif a == LJ: b = Z
            else: b = Z
            p.step(b, *p.stick(0x8000 + back)); continue
        dist = p.dist(-230, -3352); air = 0 if g else air + 1
        b = 0
        if g: b = A if fresh(p, A) and p.z < zj and dist < 800 and abs(p.v) < 60 else 0
        else: b = A if air < h else 0
        toward = p.stick(p.aim(-230, -3352)) if dist > 40 else (0, 0)
        if abs(p.v) > 60 and p.z < zb: toward = p.stick(0)           # brake
        p.step(b, *toward)
    return False


def fall(p):
    for i in range(60):
        if p.lvl == 21: return True
        p.step()
    return False


if __name__ == "__main__":
    st, seed, secs, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    n64.DLL = PLAIN
    p = Play().undump(st); t0 = p.m.polls
    if not corridor(p): raise SystemExit("corridor " + p.info())
    print("past the 50 star door", p.info(), flush=True)
    S = [(0, [], p.save())]
    S = stage(p, "climb", S, lambda r: (r.randint(0, 3), r.randint(300, 800), r.randint(16, 30), r.randint(1100, 1350), r.randint(4550, 4950), r.randint(700, 1100), r.randint(4200, 4800),
                                        r.randint(300, 800), r.randint(3900, 4500), r.choice((-1, -1, 1))), climb, lambda q: q.m.polls + q.dist(-204, 3850) / 35, secs, 6, seed)
    S = stage(p, "door", S, lambda r: (r.randint(-420, 0), r.randint(3900, 4150), r.randint(-280, -120), 0), door, lambda q: q.m.polls, secs / 2, 3, seed)
    S = stage(p, "stairs", S, lambda r: (r.randint(3, 9), 1, r.randint(-0x300, 0x180), r.randint(-0x300, 0x300), r.randint(-900, 900), r.randint(-3000, -2300),
                                         r.randint(2, 14), r.randint(-3000, 800), r.uniform(1.8, 3.2)), blj, lambda q: q.m.polls, secs * 1.5, 4, seed)
    p.load(S[0][2])
    if not fall(p): raise SystemExit("no BitS " + p.info())
    p.dump(out)
    print("best", p.m.polls - t0, S[0][1], p.info())
