"""N-06: how many different pictures does the movement plan give while the sound stays the same? Search tool (starts from a state of an input-only run).
    python scripts/pair_pics.py <out.jsonl> <seed> <seconds> <early list or -> <late> [r0]
early and late (stick held on landing frames) change the sound, so they are fixed here; the stick signs and directions are free."""
import collections
import json
import random
import sys
import time
from pair_gen import Gen, F
from mov_vc_solve import f4

if __name__ == "__main__":
    out, seed, secs, late = open(sys.argv[1], "a"), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[5])
    early = set() if sys.argv[4] == "-" else {int(x) for x in sys.argv[4].split(",")}
    r0 = int(sys.argv[6]) if len(sys.argv) > 6 else 2222
    rng, g = random.Random(seed), Gen()

    def speeds(r, p):
        """F.speeds with early and late fixed."""
        js = F.jumps(p)
        signs = {q: r.choice((-1, 0, 1)) for q in js[:9]}
        v = f4(F.V0)
        for q in range(F.BASE + 1, p + 1):
            if q in js:
                v = f4(f4(v * f4(1.5)) + f4(2.35 + 1.5 * signs.get(q, 0)))
            elif q in early:
                v = f4(v * f4(.98))
        for _ in range(late):
            v = f4(v * f4(.98))
        return float(v) + 5, signs, early, late
    F.speeds = speeds
    t0, seen, stat = time.time(), collections.Counter(), collections.defaultdict(collections.Counter)
    while time.time() - t0 < secs:
        p = rng.choice((2228, 2230, 2232, 2234, 2236))
        c = list(F.plans(rng, p))
        rng.shuffle(c)
        for pl in c:
            kick = 0 if pl["xs"][1] <= -79900 else 1
            key = (p, pl["n1"], pl["n2"], pl["yaw1"], pl["yaw2"], round(pl["xs"][1], -3))
            if seen[key]:
                continue
            seen[key] += 1
            try:
                t = g.play(pl, r0, kick)
                a = g.finish(t) if t else None
            except RuntimeError:
                a = t = None
            grp = f"{p},{pl['n1']},{pl['n2']},{kick}"
            stat[grp]["tried"] += 1
            if a:
                stat[grp]["derail"] += 1
                pl = {k: (sorted(v) if isinstance(v, (set, tuple)) else v) for k, v in pl.items()}
                out.write(json.dumps(dict(grp=grp, kick=kick, r0=r0, pic=a[1], end=hex(a[0]), wr=[[hex(x[0]), *x[1:]] for x in a[2][:4]], plan=pl, tail=t)) + "\n")
                out.flush()
    print("RESULT", {k: dict(v) for k, v in stat.items()}, flush=True)
