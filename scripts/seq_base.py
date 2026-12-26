"""Input only. Trace the US 1 Key movie once: every state key and warp edge it uses, and the polls where something starts.

    python scripts/seq_base.py runs/seq/base.json runs/seq/base.txt
"""
import json
import sys

from seq_lib import N64, S, base_entries, legal_edges, poll_run

out, log = sys.argv[1], open(sys.argv[2], "w")
m = N64()
e = base_entries()
m.movie(e + [0] * 2000)
legal = legal_edges()
keys, edges, events, prev = {}, {}, [], None


def each(s):
    global prev
    p = m.polls
    if s.key() not in keys:
        keys[s.key()] = p
    if s.type and s.edge() not in edges:
        edges[s.edge()] = p
        ok = (s.dl, s.da, s.dn) in legal.get((s.level, s.area), ())
        print(f"EDGE {'legal' if ok else 'NOT IN GRAPH'} poll {p} {s}", file=log, flush=True)
    sig = (s.level, s.area, s.mode, s.op, s.type, s.menu, s.dialog, s.flags, s.credits)
    if prev is None or sig != prev:
        events.append(p)
        print(f"poll {p} vi {m.vi} {s}", file=log, flush=True)
    prev = sig


ok = poll_run(m, len(e) + 1000, each)
print("end", ok, m.vi, m.polls, len(keys), "keys", file=log)
json.dump(dict(keys=[list(k) for k in keys], edges=[list(k) for k in edges], events=events), open(out, "w"))
