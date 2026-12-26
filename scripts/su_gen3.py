"""S-05: play the plans of su_short.py. SEARCH TOOL: the stick is aimed from a save state of an input-only run; the result is an input list, played from power-on by su_rate.py.
    python scripts/su_gen3.py show <plans.jsonl> <count>              Mario frame by frame
    python scripts/su_gen3.py make <plans.jsonl> <count> <seed> <dir> [name]   input lists for scripts/su_rate.py run"""
import json
import pathlib
import random
import sys
import su_patch  # noqa: F401
from pair_gen import Gen, F, R
from mov_vc_try import aim
from n64 import A, B, Z, CL, CR


class Gen3(Gen):
    show = False

    def go(self, b, x=0, y=0):
        q = super().go(b, x, y)
        if self.show:
            print(f"  {self.poll()} {b:04x} {x:4d} {y:4d} vi {q.vi} act {q.act:08x} p ({q.pos[0]:.0f},{q.pos[1]:.0f},{q.pos[2]:.0f}) v {q.spd:.0f} yaw {q.yaw} fl {q.floorh:.0f} cam ({q.cam[0]:.0f},{q.cam[2]:.0f})")
        return q

    def branch(self, pl, kick):
        """No jump kick: walk from movie poll p + 6 on. Returns the tail or None."""
        t, go = self.t, self.go
        self.mid = None
        for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 2, pl["yaw2"])):
            far = self.q.pos
            for _ in range(n):
                q = go(F.R, *aim(t, yaw))
                if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000:
                    break
            else:
                return None
        self.leg2 = self.poll()
        return [f"{v:08x}" for v in t.log[self.start:] + [R | (B << 16 if i == kick else 0) for i in range(8)]]


def camera(rng, r0):
    cam, q = {}, rng.randint(2192, 2200)
    while q < r0:
        cam[q] = rng.choice((CL, CR))
        q += rng.randint(2, 9)
    return cam


if __name__ == "__main__":
    P = [json.loads(s) for s in open(sys.argv[2]) if s.endswith("\n")]
    g = Gen3()
    if sys.argv[1] == "show":
        for j in P[:int(sys.argv[3])]:
            pl = j["plans"][0]
            print({k: v for k, v in pl.items() if k != "signs"})
            g.show = False
            g.prefix(pl, 2222)
            g.show = True
            tail = g.branch(pl, 0)
            print("tail", tail and len(tail))
            if tail:
                for i in range(8):
                    g.go(F.R | (B if i == 0 else 0))
    else:
        count, seed, out = int(sys.argv[3]), int(sys.argv[4]), pathlib.Path(sys.argv[5])
        name = sys.argv[6] if len(sys.argv) > 6 else "short"
        out.mkdir(parents=True, exist_ok=True)
        rng, k, tried, missed = random.Random(seed), 0, 0, 0
        while k < count and tried < 6 * count:
            tried += 1
            pl = rng.choice(rng.choice(P)["plans"])
            r0 = rng.randint(2208, 2226)
            cam = camera(rng, r0)
            try:
                tail = g.play(pl, r0, 0, cam)
            except RuntimeError as x:
                print("failed", x)
                tail = None
            if not tail:
                missed += 1
                continue
            e = g.e[:F.BASE + F.SHIFT] + [int(v, 16) for v in tail]
            json.dump(dict(name=f"{name}_{seed}_{k}", head=F.BASE + F.SHIFT, plan=pl, r0=r0, kick=0, cam=cam, polls=len(e), input=[f"{v:08x}" for v in e]), open(out / f"{name}_{seed}_{k}.json", "w"))
            k += 1
        print("made", k, "missed", missed, flush=True)
