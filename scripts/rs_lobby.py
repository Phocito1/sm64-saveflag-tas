"""S-02: from the front door through the lobby text to the upstairs key door (right leaf, x -946). Staged random search.
    python scripts/rs_lobby.py <state at the front door> <seed> <seconds> <out state>"""
import sys, time
from rs_lib import *
from rs_dry import stage

TEXT = 0x20001305
KEYDOOR = (0x1320, 0x1321, 0x132E)


def text(p):
    """Through the front door and the welcome text (DIALOG_021, shown on the first way into the castle through a door)."""
    for i in range(400):
        if p.lvl == 6 and p.act == IDLE: return True
        p.step((A if fresh(p, A) else B) if p.act == TEXT else 0)
    return False


def lobby(p, x1, vthr, n_lj, zlast, jz, hold, second, z2, x2):
    """Long jumps from the standing start, one jump (and maybe a second one) up the ramp, then into the door."""
    lj = 0; nj = 0
    for i in range(130):
        a = p.act; b = 0
        if a in KEYDOOR: return True
        if a & 0x20000 and a != WALK or a == TEXT: return False
        up = p.z < 300
        tx, tz = (x1, 100) if not up else (x2, -1074)
        if a == LJ: b = Z if lj < n_lj and p.z > zlast else 0
        elif a == LJ_LAND: b = Z | A if lj < n_lj and p.z > zlast and fresh(p, A) else 0
        elif a == CSLIDE: b = Z | (A if fresh(p, A) else 0)
        elif a == JUMP or a == DJUMP or a == TJUMP: b = A if p.vy > hold else 0
        elif a == JLAND: b = A if second and nj < 2 and fresh(p, A) else 0
        elif a == WALK:
            if lj < n_lj and p.z > zlast and p.v > vthr: b = Z
            elif p.z < (jz if nj == 0 else z2) and nj < 2 and p.z > -480: b = A if fresh(p, A) else 0
        was = a
        p.step(b, *p.stick(p.aim(tx, tz)))
        if p.act == LJ and was != LJ: lj += 1
        if p.act in (JUMP, DJUMP) and was not in (JUMP, DJUMP): nj += 1
    return False


def gen(r):
    return (r.randint(-1080, -930), r.choice((10.2, 11, 13, 16)), r.choice((1, 2, 2, 3, 3, 4)), r.randint(250, 1100), r.randint(-150, 700), r.choice((20, 20, 30, 40)),
            r.choice((0, 1, 1)), r.randint(-480, 100), r.randint(-1000, -935))


if __name__ == "__main__":
    st, seed, secs, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    n64.DLL = PLAIN
    p = Play().undump(st); t0 = p.m.polls
    if not text(p): raise SystemExit("text " + p.info())
    t1 = p.m.polls
    S = stage(p, "lobby", [(0, [], p.save())], gen, lobby, lambda q: q.m.polls + (5 if q.x < -1023 else 0), secs, 4, seed)
    p.load(S[0][2]); p.dump(out)
    print("best", t1 - t0, S[0][0] - t0, S[0][1], p.info())
