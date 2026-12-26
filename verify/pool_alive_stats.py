"""Review of N-05: summary of pool_alive.py. Reads only."""
import json, collections
A = [json.loads(x) for x in open("C:/data/N64/runs/pool_review/alive_all.jsonl")]
U = {tuple(r["dma"]): r for r in A}; W = lambda r: (r["line"], len(r["w"]), tuple(map(tuple, r["w"])))
print("search: derails", len(A), "distinct by DMA list (as in vary.py)", len(U), "distinct by trigger, task count and stray writes", len({W(r) for r in U.values()}))
print("  of the distinct: running after 7 VIs", sum(r["ok7"] for r in U.values()), "after 120 VIs", sum(r["ok120"] for r in U.values()))
lw = [tuple(a for w in r["w"][1:] for a in w) for r in U.values()]
print("  with a later in-range write", sum(map(bool, lw)), "different later addresses", len({a for w in lw for a in w}))
try: Q = [json.loads(x) for x in open("C:/data/N64/runs/pool_review/alive_real.jsonl")]
except FileNotFoundError: Q = []
if Q:
    g = [q for q in Q if q["real"]]; same = [q for q in g if q["real"]["dma"] == q["search"]["dma"]]; sw = [q for q in g if q["real"]["w"] == q["search"]["w"]]
    print("replayed from power-on", len(Q), "derailed", len(g), "same DMA lists as in the search", len(same), "same stray writes", len(sw))
    print("  running after 120 VIs from power-on", sum(q["real"]["ok120"] for q in g), "| in the search: after 7 VIs", sum(q["search"]["ok7"] for q in g), "after 120 VIs", sum(q["search"]["ok120"] for q in g))
    h = [q for q in g if any(q["search"]["w"][1:])]; print("  inputs with a later in-range write in the search", len(h), "same later writes from power-on", sum(q["real"]["w"][1:] == q["search"]["w"][1:] for q in h))
    print("  first derailed task the same", sum(q["real"]["dma"][0] == q["search"]["dma"][0] for q in g), "per trigger same/all", dict(collections.Counter((q["line"], q["real"]["dma"] == q["search"]["dma"]) for q in g)))
