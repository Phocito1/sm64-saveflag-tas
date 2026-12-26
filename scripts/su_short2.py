"""S-05 part 2: short setup (su_short.py: no jump kick) on the earlier long jump chain (su_patch2.py).
    python scripts/su_short2.py plan <seconds> <seed> <n,n,..> <last>     offline; n = number of long jumps after the base, last = polls from the base to the bad frame at most. Appends runs/su/short2.<seed>.jsonl
    python scripts/su_short2.py show <plans.jsonl> <count>
    python scripts/su_short2.py make <plans.jsonl> <count> <seed> <dir> [name]    input lists for scripts/su_rate.py run. TOOLING: the stick is aimed from a save state of an input-only run."""
import collections
import json
import pathlib
import random
import sys
import time
import su_patch2 as P
import su_short as S
from fast_plans import index
S.height = P.height
BASE = P.B["base"]

if __name__ == "__main__":
    if sys.argv[1] == "plan":
        secs, seed, ps, cap = float(sys.argv[2]), int(sys.argv[3]), [BASE + 2 * int(q) - 1 for q in sys.argv[4].split(",")], BASE + int(sys.argv[5])
        r, t0, n, best = random.Random(seed), time.time(), 0, collections.Counter()
        f = open(P.ROOT / f"runs/su/short2.{seed}.jsonl", "a")
        while time.time() - t0 < secs:
            n += 1
            kinds = {}
            for q in S.plans(r, r.choice(ps), cap):
                if q["xs"][q["i"]] > -80900:                 # the camera place is only known to some hundred units
                    continue
                best[q["bad"] + P.su_patch.su_lib.SHIFT, q["i"], q["p"], index(q["xs"][q["i"]])] += 1
                kinds.setdefault((q["yaw1"], q["n2"], round(q["xs"][q["i"]], -4), round(q["yaw2"], -9)), q)
            if kinds:
                f.write(json.dumps({"p": next(iter(kinds.values()))["p"], "plans": list(kinds.values())}) + "\n")
                f.flush()
        print("speeds", n)
        for k, c in sorted(best.items())[:30]:
            print("bad frame at poll %d, %d after leg 2, p %d, pan index %d:" % k, c)
        sys.exit()
    from su_gen3 import Gen3, F, R, B
    from n64 import CL, CR
    J = [json.loads(s) for s in open(sys.argv[2]) if s.endswith("\n")]
    g = Gen3()
    if sys.argv[1] == "show":
        for j in J[:int(sys.argv[3])]:
            pl = j["plans"][0]
            print({k: v for k, v in pl.items() if k != "signs"})
            g.show = False
            g.prefix(pl, BASE + 16)
            print("before leg 1", g.q.pos, g.q.spd, hex(g.q.act), "cam mode place", [round(t, 1) for t in P.B["cam"]])
            g.show = True
            tail = g.branch(pl, 0)
            print("tail", tail and len(tail))
            for i in range(6 if tail else 0):
                g.go(F.R | (B if i == 0 else 0))
    else:
        count, seed, out, name = int(sys.argv[3]), int(sys.argv[4]), pathlib.Path(sys.argv[5]), sys.argv[6] if len(sys.argv) > 6 else "early"
        out.mkdir(parents=True, exist_ok=True)
        rng, k, tried, missed = random.Random(seed), 0, 0, 0
        while k < count and tried < 6 * count:
            tried += 1
            pl = rng.choice(rng.choice(J)["plans"])
            r0, cam, q = rng.randint(BASE + 12, pl["p"] - 8), {}, BASE + rng.randint(2, 8)
            while q < r0:
                cam[q] = rng.choice((CL, CR))
                q += rng.randint(2, 9)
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
