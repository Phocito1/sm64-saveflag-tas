"""N-08: what stops a trial, and replay of chosen trials from power-on.   Input only, no RAM writes.

  python scripts/ext_replay.py stops <per file> <file glob>        every stopped trial again from its state with fresh keys; prints the exception (or the loop) that stops it
  python scripts/ext_replay.py power <file> <n> <trial|control>    trial n of the log from power-on, or the unchanged movie over the same polls.
                                                                   ONE RUN PER PROCESS: a second console in the same process does not run properly (Mario stays at 0).
"""
import collections
import json
import sys

import numpy as np

import ext_fuzz as F
from ext_lib import KEYS, RUNS, Ext, name, read, sym

T = sym("gGlobalTimer")


def inputs(r):
    if "tail" in r: return [int(v, 16) for v in r["tail"]]
    return F.tail(r["kind"], r["first"], F.STRETCH[r["st"]][2], r["s"])[1]


def go(c, r, t, base, extra=60):
    """Runs t after the movie part; returns (last exception, stopped, farthest, all events)."""
    c.movie([0] * r["first"] + t + [t[-1]] * 400); far, stuck, last, ev, vis = 0, 0, -1, [], 0
    while c.polls < r["first"] + len(t) + 5 and stuck < extra and vis < 8 * len(t) + extra:
        c.frame(); vis += 1; g = c.u32(T); stuck, last = (stuck + 1 if g == last else 0), g
        x, y, z, v = c.mario()
        if c.polls > r["first"]: far = max(far, abs(x), abs(z))
    ev = c.events()
    return next((e for e in reversed(ev) if e["kind"] == "X"), None), stuck >= extra, far, ev


def stops():
    per = int(sys.argv[2]); c = Ext(); c.frame(5); base = np.load(KEYS); tot = collections.Counter(); ex = {}
    for f in sorted(RUNS.glob(sys.argv[3])):
        k = 0
        for l in open(f):
            r = json.loads(l)
            if not r["stuck"] or k >= per: continue
            k += 1
            c.back(read(RUNS / f"st_{r['first']}.bin")); c.reset_keys(base); c.on(True); c.events()
            x, st, far, ev = go(c, r, inputs(r), base)
            if x: key = f"{x['pc']} <- {x['ra']} code {x['val']}"
            else:
                pcs = collections.Counter()
                key = f"no exception, stopped {st}"
            tot[key] += 1; ex.setdefault(key, f"{f.name}:{r['n']} first {r['first']} {r['st']} {r['kind']} far {far:.0f} level {r['level']}")
        print(f.name, k, dict(tot), flush=True)
    for a, b in tot.most_common(): print(b, a, "| first example", ex[a])


def power():
    rows = {json.loads(l)["n"]: json.loads(l) for l in open(RUNS / sys.argv[2])}; base = np.load(KEYS)
    for n in [int(sys.argv[3])]:
        r = rows[n]; t = inputs(r)
        for what, tail in (("trial", t), ("control: movie input", F.MOVIE[r["first"]:r["first"] + len(t)])):
            if not what.startswith(sys.argv[4]): continue
            c = Ext(); c.reset_keys(base); c.on(True); c.movie(F.MOVIE[:r["first"]] + list(tail) + [0] * 100)
            far, stuck, last, vis = 0, 0, -1, 0
            while c.polls < r["first"] + len(t) and stuck < 200:
                c.frame(); vis += 1
                if c.polls > 100: g = c.u32(T); stuck, last = (stuck + 1 if g == last else 0), g
                if c.polls > r["first"]: x, y, z, v = c.mario(); far = max(far, abs(x), abs(z))
            ev = c.events(); k = collections.Counter(e["kind"] for e in ev)
            print(f"{sys.argv[2]}:{n} {what} | first {r['first']} | far {far:.0f} | stopped {stuck >= 200} at poll {c.polls} | events {dict(k)}")
            print("      N and D sites", collections.Counter((e["kind"], e["pc"].split("+")[0], e["to"].split(" +")[0]) for e in ev if e["kind"] in "ND").most_common(12))
            for e in ev:
                if e["kind"] in "WTJXR": print("     ", e["kind"], e["pc"], "<-", e["ra"], e["addr"], e["to"], e["val"], "poll", e["poll"])


if __name__ == "__main__": {"stops": stops, "power": power}[sys.argv[1]]()
