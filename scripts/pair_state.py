"""N-06 search tool: play jobs from a save state of the input-only run at poll 2249 (not from power-on, so L2 only) and note derail, list end, picture.
    python scripts/pair_state.py <jobs.jsonl> <out.jsonl> [part of]"""
import json
import sys
import time
from pair_gen import Gen

if __name__ == "__main__":
    J = [json.loads(l) for l in open(sys.argv[1])]
    if len(sys.argv) > 4:
        J = J[int(sys.argv[3])::int(sys.argv[4])]
    g, t0, n = Gen(), time.time(), 0
    with open(sys.argv[2], "a") as f:
        for j in J:
            g.t.m.load(g.s[0])
            a = g.finish(j["tail"])
            n += a is not None
            f.write(json.dumps(dict(name=j["name"], derail=a is not None, end=a and a[0], pic=a and a[1], wr=a and [[hex(x[0]), *x[1:]] for x in a[2][:4]])) + "\n")
            f.flush()
    print("jobs", len(J), "derails", n, "seconds", round(time.time() - t0))
