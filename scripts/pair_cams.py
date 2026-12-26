"""N-06: camera variants of ONE movement plan.   python scripts/pair_cams.py <out jobs.jsonl> <plan jobs file> <plan name> <mode> [args]
modes: r0 = R held from each poll 2193..2225;  lr = every left/right choice for C clicks at the given polls (same number and times of clicks), R from 2222"""
import itertools
import json
import sys
from pair_gen import Gen
from n64 import CL, CR

if __name__ == "__main__":
    out, src, name, mode = sys.argv[1:5]
    j = next(x for x in map(json.loads, open(src)) if x["name"] == name)
    pl, g = j["plan"], Gen()
    kick = j.get("kick", 0)
    if mode == "r0":
        todo = [(f"r{r}", r, {}) for r in range(2193, 2226)]
    else:
        slots = [int(x) for x in sys.argv[5].split(",")]
        todo = [("c" + "".join(s), 2222, {q: CL if x == "L" else CR for q, x in zip(slots, s)}) for s in itertools.product("LR", repeat=len(slots))]
    n, pics = 0, set()
    with open(out, "a") as f:
        for tag, r0, cam in todo:
            try:
                t = g.play(pl, r0, kick, cam)
                a = g.finish(t) if t else None
            except RuntimeError:
                t = a = None
            if not a:
                print(tag, "missed" if t is None else "no derail", flush=True)
                continue
            n += 1
            pics.add(a[1])
            f.write(json.dumps(dict(name=f"{name.replace('_', '')}_{tag}", tail=t, plan=pl, kick=kick, r0=r0, cam={str(k): v for k, v in cam.items()}, state_pic=a[1], state_end=a[0])) + "\n")
            f.flush()
    print("variants", n, "of", len(todo), "pictures in the state search", len(pics))
