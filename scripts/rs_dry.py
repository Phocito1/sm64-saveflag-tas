"""S-02: drained moat. Pit -> water jump -> moat floor -> long jump -> jump, wall kick off the west bank near the corner (-4132, -562) -> glide along
the south bank -> up on the lawn. Staged random search from the landing state, fixed seeds. Building only.
    python scripts/rs_dry.py <state> <seed> <seconds per stage> <out state>"""
import sys, time
from rs_lib import *


def swim_dry(p, tx, tz, jump_i, up=-60):
    """Swim from the landing towards (tx, tz), water jump on poll jump_i (or the first poll after it where the game accepts it)."""
    for i in range(jump_i + 14):
        if p.act == WJUMP: return True
        if i > 5 and not p.act & 0x2000: return False
        err = cs16(p.aim(tx, tz) - p.yaw) if i > 1 else 0
        sx = -max(-80, min(80, max(-700, min(700, err // 6)) // 9))
        sx = 0 if abs(sx) < 4 else (sx + 6 if sx > 0 else sx - 6)
        a, t, b, sy = p.act, timer(p), 0, 0
        if p.y < -950: sy = up
        elif p.y < -900: sy = up // 2
        if i >= jump_i:
            sy = -80; b = A if fresh(p, A) else 0
        elif i >= jump_i - 1: b = 0
        elif a == SWIM_END: b = A if t >= 7 else 0
        elif a not in (BREAST, 0x300024D2): b = A if fresh(p, A) else 0
        p.step(b, max(-86, min(86, sx)), sy)
    return p.act == WJUMP


def to_floor(p, tx, tz, mode, dly):
    """Water jump -> moat floor at -511. Ends when Mario runs or starts a jump there."""
    for i in range(110):
        a = p.act
        if a & 0x2000 and i > 2: return False
        if p.y > -515 and grounded(p) and a in (WALK, DJLAND, JLAND, FFLAND) : return True
        b = 0
        if a == LEDGE: b = A if fresh(p, A) and i > 0 else 0
        elif a == JLAND: b = A if timer(p) >= dly and fresh(p, A) else 0
        elif a in (JUMP, DJUMP): b = A
        elif a == WALK: b = A if fresh(p, A) else 0
        elif a == WJUMP: b = 0
        p.step(b, *p.stick(p.aim(tx, tz)))
    return False


def wall_gap(p):
    """Room to the two bank walls at the corner (-4132, -562); Mario stops 50 units before a wall."""
    dx, dz = p.x + 4132, p.z + 562
    return min(0.844 * dx - 0.537 * dz, 0.188 * dx - 0.982 * dz) - 50


def ground_run(p, x1, z1, n_ground, lj, x2, z2, jump_z):
    """Run and (lj) long jump over the moat floor, then a jump at the wall. Ends in the poll where the wall is hit."""
    done = 0; k = 0; J = 0
    for i in range(110):
        a = p.act; g = grounded(p)
        if J and g or a in (0x010208B0, 0x010208B4, 0x010208B6): return False
        if a == HITWALL: return J == 1
        tx, tz = (x1, z1) if done < lj else (x2, z2)
        b = 0
        if a in (JUMP, DJUMP, TJUMP):
            J = 1 if p.z > jump_z - 200 or done >= lj else 0
            b = A if p.vy > 20 and wall_gap(p) > 1.15 * abs(p.v) else 0
        elif a == WALK:
            k += 1
            if done < lj:
                if k > n_ground: b = Z
            elif p.z > jump_z: b = A if fresh(p, A) else 0
        elif a == CSLIDE: b = Z | (A if fresh(p, A) else 0)
        elif a == LJ: done = max(done, 1) if done else 1; b = 0; k = 0
        elif a == LJ_LAND: b = 0
        p.step(b, *p.stick(p.aim(tx, tz)))
    return False


def two_jumps(p, x1, z1, n_walk, hold, x2, z2):
    """Run, single jump, double jump into the west bank wall. Ends in the poll of the wall hit."""
    k = 0; nj = 0
    for i in range(110):
        a = p.act; b = 0
        if a == HITWALL: return nj == 2
        if a in (0x010208B0, 0x010208B4, 0x010208B6) or a & 0x2000: return False
        if a == WALK:
            k += 1
            if nj == 0 and k > n_walk: b = A if fresh(p, A) else 0
            elif nj: return False
        elif a == JLAND and nj: b = A if fresh(p, A) else 0
        elif a == JUMP: nj = 1; b = A if p.vy > hold else 0
        elif a == DJUMP and nj: nj = 2; b = A if p.vy > 20 and wall_gap(p) > 1.15 * abs(p.v) else 0
        p.step(b, *p.stick(p.aim(x1, z1) if nj < 2 else p.aim(x2, z2)))
    return False

def kick(p, yaw, side, slow):
    """Wall kick on the poll after the hit, then glide along the south bank and land or grab the edge."""
    p.step(A if fresh(p, A) else 0, *p.stick(yaw))
    if p.act != WKICK:
        p.step(A if fresh(p, A) else 0, *p.stick(yaw))
        if p.act != WKICK: return False
    for i in range(60):
        a = p.act
        if a == LEDGE: return False
        if grounded(p): return p.y > 340
        p.step(A, *p.stick(yaw if p.y < side else yaw - 0x1000, 80 if p.v > slow else 0))
    return False


def up(p, tx=-3000, tz=-150):
    """From a ledge grab to running."""
    for i in range(40):
        if p.act in (WALK, JLAND, FFLAND, DJLAND) and p.y > 340: return True
        p.step(A if p.act == LEDGE and fresh(p, A) else 0, *p.stick(p.aim(tx, tz)))
    return False


def rest(p): return p.m.polls + p.dist(-560, 0) / 46 - 0.4 * min(p.v, 48)


def known(name):
    """Parameters that worked before in this stage (scripts/rs_known.json, written by rs_route.py). Tried first, so a new hit file starts from the best known route."""
    f = pathlib.Path(__file__).with_name("rs_known.json")
    k = pathlib.Path(sys.argv[0]).name + (sys.argv[5] if "bridge" in sys.argv[0] and len(sys.argv) > 5 else "") + ":" + name
    return json.loads(f.read_text()).get(k, []) if f.exists() else []


def stage(p, name, starts, gen, play, score, secs, keep=5, seed=0):
    r = random.Random(seed * 1000 + sum(map(ord, name))); t = time.time(); out = []; n = 0
    first = [(s, v) for v in known(name) for s in starts[:2]]
    k = len(first); first = first[seed % 4::4] + first if k > 24 else first
    while time.time() - t < secs or (first and not out and time.time() - t < 4 * secs):
        if first: s, v = first.pop(0)
        elif out and r.random() < 0.35:                      # small change of a good one: same start, one or two values taken from a new draw
            q = out[r.randrange(min(len(out), 5))]; s = next((x for x in starts if x[1] == q[1][:-1]), starts[0]); w = gen(r)
            v = tuple(w[i] if r.random() < 0.3 else q[1][-1][i] for i in range(len(w)))
        else: s, v = starts[r.randrange(len(starts))], gen(r)
        n += 1
        p.load(s[2])
        try: ok = play(p, *v)
        except Dead: ok = False
        if ok: out.append((score(p), s[1] + [v], p.save()))
        if len(out) > 60:
            out = pick(out, keep)
    out = pick(out, keep)
    print(f"{name}: {n} tries, kept {len(out)}")
    for q in out[:3]:
        p.load(q[2]); print(f"   {q[0]:.1f} {q[1][-1]} {p.info().split(' ', 2)[2]}", flush=True)
    if not out: raise SystemExit("nothing in stage " + name)
    return out


def pick(out, keep):
    out.sort(key=lambda q: q[0]); seen = set(); r = []
    for q in out:
        k = round(q[0], 2)
        if k not in seen: seen.add(k); r.append(q)
    return r[:keep]


if __name__ == "__main__":
    st, seed, secs, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    n64.DLL = PLAIN
    p = Play().undump(st); t0 = p.m.polls
    s = [(0, [], p.save())]
    to_wall = lambda q: q.m.polls + q.dist(-4170, -716) / 44 - 0.35 * min(q.v, 48)

    def first(p, tx, j, ax, mode, dly):
        return swim_dry(p, tx, -3000, j) and to_floor(p, ax, -1500, mode, dly)
    s = stage(p, "floor", s, lambda r: (r.choice((-3950, -3850, -3750, -3680)), r.randint(82, 98), r.randint(-4100, -3500), 0, r.randint(0, 2)),
              first, to_wall, secs, 5, seed)
    wall_score = lambda q: q.m.polls + max(0, -45 - q.y) + (0 if q.x < -4100 and q.z > -800 and 0x9000 < (q.yaw & 0xFFFF) < 0xC400 else 300)
    s = stage(p, "wall", s, lambda r: (r.randint(-4000, -3600), r.randint(-1500, -900), r.randint(0, 14), r.choice((20, 20, 28, 36)),
                                       r.randint(-4350, -4180), r.randint(-760, -600)), two_jumps, wall_score, secs * 2, 8, seed)
    s = stage(p, "kick", s, lambda r: (round(r.uniform(-20, 62) * 32768 / 180), r.choice((250, 300, 900, 900)), r.choice((0, 0, 24, 20))),
              lambda p, *v: kick(p, *v) and up(p), rest, secs, 5, seed)
    p.load(s[0][2]); p.dump(out)
    print("best", s[0][0] - t0, s[0][1], p.info())
