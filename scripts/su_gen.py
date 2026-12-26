"""S-05: play the plans of su_plans.py (leg 1 in the frame before the elevator turns). SEARCH TOOL: the stick is aimed from a save state of an input-only run; the result is an input list.
    python scripts/su_gen.py <plans.jsonl> <count>     shows Mario frame by frame"""
import json
import sys
import su_patch  # noqa: F401
import pair_gen
from pair_gen import Gen, F, R
from mov_vc_solve import YAW0
from mov_vc_try import aim
from n64 import A, B

LEG1 = 2249


class Gen2(Gen):
    show = False

    def go(self, b, x=0, y=0):
        q = super().go(b, x, y)
        if self.show:
            print(f"  {self.poll()} {b:04x} {x:4d} {y:4d} vi {q.vi} act {q.act:08x} p ({q.pos[0]:.0f},{q.pos[1]:.0f},{q.pos[2]:.0f}) v {q.spd:.0f} yaw {q.yaw} fl {q.floorh:.0f} cam ({q.cam[0]:.0f},{q.cam[2]:.0f})")
        return q

    def branch(self, pl, kick):
        """From p + 6 on. -> input tail or None. pl["leg1"] overrides the poll of the first far step."""
        t, go, leg = self.t, self.go, pl.get("leg1", LEG1)
        go(F.R | A, *aim(t, YAW0))
        go(F.R | A | B)
        for i in range(3):
            go(F.R, 0, -80 if i < pl["late"] - 5 else 0)
        far = self.q.pos
        while self.poll() < leg:
            q = go(F.R, *aim(t, pl["yaw1"] if leg - self.poll() - 1 <= pl["n1"] else YAW0))
        if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) < 30000:
            return None
        self.mid = t.save()
        far = q.pos
        for _ in range(pl["n2"] + 3):
            q = go(F.R, *aim(t, pl["yaw2"]))
            if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                break
        else:
            return None
        self.leg2 = self.poll()
        return [f"{v:08x}" for v in t.log[self.start:] + [R | (B << 16 if i == kick else 0) for i in range(8)]]


if __name__ == "__main__":
    P = [json.loads(s) for s in open(sys.argv[1])]
    g = Gen2()
    for j in P[:int(sys.argv[2])]:
        pl = j["plans"][0]
        print({k: v for k, v in pl.items() if k != "signs"})
        g.show = False
        g.prefix(pl, 2222)
        g.show = True
        tail = g.branch(pl, 0 if pl["xs"][1] <= -79900 else 1)
        print("tail", tail and len(tail))
        if tail:
            for i in range(60):
                q = g.go(F.R | (B if i == 0 else 0))
                if g.t.level != 18:
                    print("LEFT THE LEVEL at movie poll", g.poll(), "vi", q.vi)
                    break
