"""S-02: full moat. Ride the current south, swim along the south side under the bridge to the lake, walk or water-jump out on the lake shore near (3400, 800),
long jump over the lawn to the bridge. Staged random search, fixed seeds. Building only (save states).
    python scripts/rs_wet.py <state> <seed> <seconds> <out state>
Dropped idea: slope beside the waterfall in the north-west. The current there is 28 to the south, the same as the top swim speed (runs/rs/wet*.out)."""
import sys
from rs_lib import *
from rs_dry import stage


def steer(p, x, z):
    err = cs16(p.aim(x, z) - p.yaw)
    sx = -max(-80, min(80, max(-700, min(700, err // 5)) // 8))
    return max(-86, min(86, 0 if abs(sx) < 4 else (sx + 6 if sx > 0 else sx - 6)))


def swim_path(p, pts, up, lead, lim=420):
    """Swim through the points; to the next one when nearer than lead. Pitch up while deep."""
    j = 0
    for i in range(lim):
        a = p.act
        if i > 5 and not a & 0x2000: return False
        while i > 5 and j < len(pts) and p.dist(*pts[j]) < lead: j += 1
        if j == len(pts): return True
        t, b, sy = timer(p), 0, 0
        if p.y < -260: sy = -up
        elif p.y < -175: sy = -up // 2
        if a == SWIM_END: b = A if t >= 7 else 0
        elif a not in (BREAST, 0x300024D2): b = A if fresh(p, A) else 0
        p.step(b, steer(p, *pts[j]) if i > 1 else 0, sy)
    return False


def shore(p, tx, tz, jd, gx, gz):
    """Last part of the swim: at the surface, water jump at distance jd (0 = just walk out), jump on over the steep strip until the floor can be walked on."""
    for i in range(110):
        a = p.act
        if a & 0x2000:
            near = p.dist(tx, tz) < jd and p.y > -164
            if near: b = A if fresh(p, A) else 0
            elif a == SWIM_END: b = A if timer(p) >= 7 else 0
            elif a in (BREAST, 0x300024D2): b = 0
            else: b = A if fresh(p, A) else 0
            p.step(b, steer(p, tx, tz), -80 if near else 0); continue
        if a in (0x010208B0, 0x010208B4, 0x010208B6, 0x02020467): return False
        g = grounded(p); fl = p.m.u32(M + 0x68)
        if g and p.m.f32(fl + 0x20) > 0.75 and p.y > -110: return True
        p.step(A if a != WJUMP and (not g or fresh(p, A)) else 0, *p.stick(p.aim(gx, gz)))
    return False


def to_bridge(p, x1, z1, stop):
    """Run and long jump from the shore to the lawn on the east side of the bridge."""
    pts = [(x1, z1), (1500, 150)]; j = 0
    for i in range(140):
        a = p.act
        if a & 0x2000 or a in (0x010208B0, 0x010208B4, 0x010208B6, 0x02020467, 0x00020461, 0x00020462, 0x20001306): return False
        if j == 0 and (p.dist(*pts[0]) < 250 or p.x < x1): j = 1
        if p.x < stop and a in (LJ_LAND, WALK): return True
        want = p.aim(*pts[j]); off = abs(cs16(want - p.yaw))
        p.step(lj_buttons(p, off), *p.stick(want))
    return False


if __name__ == "__main__":
    st, seed, secs, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    n64.DLL = PLAIN
    p = Play().undump(st); t0 = p.m.polls
    S = [(0, [], p.save())]
    S = stage(p, "west", S, lambda r: ([(r.randint(-3950, -3500), r.randint(-3200, -2200)), (r.randint(-3400, -2200), r.randint(-1500, -900))], r.randint(25, 80), r.randint(250, 600)),
              swim_path, lambda q: q.m.polls + q.dist(3500, -750) / 32, secs, 6, seed)
    S = stage(p, "south", S, lambda r: ([(r.randint(2700, 3500), r.randint(-1300, -780)), (r.randint(3700, 4000), r.randint(-350, 0))], 60, r.randint(250, 600)),
              swim_path, lambda q: q.m.polls + q.dist(3500, 800) / 28, secs * 1.5, 6, seed)
    S = stage(p, "shore", S, lambda r: (r.randint(3150, 3600), r.randint(500, 1150), r.choice((0, 150, 250, 350, 450)), r.randint(2300, 3100), r.randint(0, 900)),
              shore, lambda q: q.m.polls + q.dist(1500, 150) / 40 - 0.3 * q.v, secs, 6, seed)
    S = stage(p, "lawn", S, lambda r: (r.randint(2300, 3100), r.randint(100, 700), r.randint(2100, 2600)),
              to_bridge, lambda q: q.m.polls + q.dist(700, 150) / 46 - 0.3 * min(48, q.v), secs, 5, seed)
    p.load(S[0][2]); p.dump(out)
    print("best", S[0][0] - t0, S[0][1], p.info())
