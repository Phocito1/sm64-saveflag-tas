"""S-08: speed planner for the exit setup. The stick in the first long jumps can add any amount from -1.5 to +1.5, so the speed is tuned with a half pressed stick instead of only full presses (S-07: 1 plan in 30 worked, because the real stick was not full).
Rules as in s07_plan.cpp; float arithmetic of the game: mario_actions_airborne.c update_air_without_turn, mario_actions_moving.c:334-348."""
import json, math
import numpy as np
f4 = np.float32
FAR, LAST = 2302, 2300


class Plan:
    def __init__(self, root, head, plans):
        b = open(root / "runs/s07/tables.bin", "rb").read()
        self.sine, self.fl = np.frombuffer(b, "<f4", 5120), np.frombuffer(b, "u1", 512 * 512, 5120 * 4 + 1025 * 2)
        self.x, self.z, self.yaw = f4(head["start"][0]), f4(head["start"][1]), head["yaw0"]
        self.S, self.C = self.sin(self.yaw), self.cos(self.yaw)
        self.v0 = head["v0"]
        self.p0, w = head["base"] + 53, sorted(-p["w"] for p in plans)
        self.lo, self.hi = w[0] + 8, w[-1] - 8                       # speeds of the far step that give the exit
        self.mid = (self.lo + self.hi) / 2
        self.sticks = [(x, y) for x in range(-80, 81) for y in range(-80, 81) if x * x + y * y <= 81 * 81]
        t = []
        for x, y in self.sticks:
            sx, sy = [0 if abs(v) < 8 else v - 6 if v > 0 else v + 6 for v in (x, y)]
            m = math.hypot(sx, sy)
            t.append((min(m / 64, 1) ** 2, math.atan2(sx, -sy) * 32768 / math.pi if m else 0))
        self.mag, self.ang = np.array([a for a, _ in t]), np.array([a for _, a in t])

    def sin(self, a): return self.sine[(a & 0xFFFF) >> 4]
    def cos(self, a): return self.sine[((a & 0xFFFF) >> 4) + 1024]

    def stick(self, cam, d):
        """Stick that adds d to the speed (forward = towards his facing), sideways push small. -> (x, y)"""
        if not d:
            return 0, 0
        r = (self.ang + cam - self.yaw + 32768) % 65536 - 32768        # intended yaw against his facing
        a = r * math.pi / 32768
        add, side = 1.5 * self.mag * np.cos(a), np.abs(self.mag * np.sin(a))
        i = int(np.argmin(np.abs(add - d) + .004 * side + (self.mag == 0) * 9))
        return self.sticks[i]

    def step(self, v, q, d, dec):
        """-> (speed after poll q, speed that moves him in poll q)"""
        if q <= LAST and (q - self.p0) % 2 == 1:
            v = f4(f4(v * f4(1.5)) + f4(.35))
            v = f4(f4(v + f4(d)) + f4(2))
            return v, v
        if q in dec:
            return f4(v * f4(.98)), v
        return v, None

    def floor(self, w):
        """Is there a floor below the first quarter step with speed w?"""
        def s16(a): return (int(a) + 32768) % 65536 - 32768
        a, b = s16(float(self.x + f4(w * self.S / f4(4)))), s16(float(self.z + f4(w * self.C / f4(4))))
        if 1030 < a < 1420 and -6570 < b < -5940:
            return True
        if not (-8192 < a < 8192 and -8192 < b < 8192):
            return False
        return bool(self.fl[((a + 8192) >> 5) * 512 + ((b + 8192) >> 5)])

    def run(self, v, q0, add, dec, check=True):
        """Speed v after poll q0. add = {poll: stick speed}, dec = polls with the stick back. -> speed of the far step, or None if a floor comes earlier"""
        v = f4(v)
        w = v
        for q in range(q0 + 1, FAR + 1):
            v, m = self.step(v, q, add.get(q, 0), dec)
            w = m if m is not None else w
            if check and q < FAR and self.floor(w):
                return None
        return -float(w)

    def tune(self, v, q0, q1, n, rng, tries=60):
        """Find (stick speed at poll q1, landing polls with the stick back) so that the far step is right. n = number of stick-back polls before 2301 or None"""
        free = [q for q in range(max(q0 + 1, 2273), LAST) if (q - self.p0) % 2 == 0]
        for _ in range(tries):
            k = n if n is not None else rng.randint(6, 13)
            if k > len(free):
                continue
            dec = set(rng.sample(free, k)) | {2301, 2302}
            a, b = self.run(v, q0, {q1: -1.5}, dec, False), self.run(v, q0, {q1: 1.5}, dec, False)
            if not min(a, b) <= self.mid <= max(a, b):
                continue
            d = -1.5 + 3 * (self.mid - a) / (b - a)
            r = self.run(v, q0, {q1: d}, dec)
            if r and self.lo <= r <= self.hi:
                return d, sorted(dec)
        return None

    def coarse(self, rng, n, q1=2256):
        """Random stick speeds for the jumps before q1 with which jump q1 can still reach the right final speed with n stick-back polls (None = any number)"""
        js = [q for q in range(self.p0 + 1, q1) if (q - self.p0) % 2]
        G = {}
        for k in [n] if n is not None else range(6, 14):
            dec = set(range(2273, 2273 + 2 * k, 2)) | {2301, 2302}
            a, b = self.run(-1e4, q1 - 1, {}, dec, False), self.run(-1.1e4, q1 - 1, {}, dec, False)
            g = (b - a) / 1e3
            G[k] = g, a / g - 1e4                                  # final = g * (|v| + c)
        while True:
            d, v = {q: rng.uniform(-1.5, 1.5) for q in js}, f4(self.v0)
            for q in range(self.p0 + 1, q1):
                v, _ = self.step(v, q, d.get(q, 0), ())
            for k, (g, c) in G.items():
                if abs(self.mid / g - c + float(v)) < .5:            # one tuned jump gives +-1.5 / 1.5 = 1 at most
                    return d, k

    def decs(self, v, q0, old, rng, most, tries=30):
        """Other landing polls for the stick back, same number, from speed v after poll q0 (q0 past the tuning). -> list of polls or None"""
        free = [q for q in range(max(q0 + 1, 2273), LAST) if (q - self.p0) % 2 == 0]
        fix, mov = [q for q in old if q <= q0 or q > LAST], [q for q in old if q0 < q <= LAST]
        for _ in range(tries):
            s = set(mov)
            for _ in range(rng.randint(1, most)):
                if s:
                    s.discard(rng.choice(sorted(s)))
            while len(s) < len(mov):
                s.add(rng.choice(free))
            if s == set(mov):
                continue
            r = self.run(v, q0, {}, s | set(fix))
            if r and self.lo <= r <= self.hi:
                return sorted(s | set(fix))
        return None
