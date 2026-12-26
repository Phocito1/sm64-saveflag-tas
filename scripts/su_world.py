"""S-05: the shorter setup for the hit searches. Use it like scripts/fast_lib.py:
    import su_patch2                      # FIRST. Head = runs/su/prefix_best.json (or environment SU_BASE)
    from su_world import World2           # instead of fast_lib.World; same methods (make, twig, play, tail_state, sound)
Plans must fit the head: "base" of the plan = "name" of the head file (runs/su/clean*.jsonl, made by su_multi.py + su_filter.py). Kick is always 0.
Plays start from save states of an input-only run (L2, search only), as in fast_lib.
    python scripts/su_world.py <plans.jsonl> <count>      test: make and play some plans"""
import json
import random
import sys
import su_patch2 as P
import fast_lib as L
from fast_lib import F, R, B, aim


class World2(L.World):
    def branch(self, pl, kick=0):
        """No jump kick: Mario walks from p + 6 on. -> (tail, state from before the second far move) or None"""
        g, mid = self.g, None
        for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 2, pl["yaw2"])):
            far, mid = g.q.pos, self.plain.save()
            for _ in range(n):
                q = g.go(F.R, *aim(g.t, yaw))
                if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                    break
            else:
                return None
        return [f"{v:08x}" for v in g.t.log[g.start:] + [R | (B << 16 if i == 0 else 0) for i in range(8)]], mid


if __name__ == "__main__":
    name = P.B.get("name")
    pool = [q for l in open(sys.argv[1]) for q in json.loads(l)["plans"] if q["base"] == name]
    w, r, n, ok = World2(), random.Random(3), int(sys.argv[2]), 0
    print("head", name, "HEAD", L.HEAD, "plans", len(pool), flush=True)
    for i in range(n):
        pl, base = r.choice(pool), P.B["base"]
        x = w.make(pl, r.randint(base + 12, pl["p"] - 8), 0, {})
        a = x and w.play(x[1], x[0], cap=30)
        ok += bool(a)
        print(i, "tail" if x else "missed", a and {k: a[k] for k in ("end", "pic", "odd", "alive")}, "bad poll planned", pl["bad"] + 53, flush=True)
    print("derails", ok, "of", n)
