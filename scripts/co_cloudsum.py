"""S-14: summary of runs/co/cloud*.jsonl.  python scripts/co_cloudsum.py [file ...]"""
import collections, json, pathlib, sys
R = [json.loads(l) for f in (sys.argv[1:] or ["cloud.jsonl"]) for l in open(pathlib.Path("runs/co") / f)]
for mode in ("small", "mid", "big", "wide"):
    q = [r for r in R if r["mode"] == mode]; V = sorted({r["i"] for r in q}); names = list(dict.fromkeys(r["name"] for r in q))
    if not q: continue
    print(f"== {mode}: {len(V)} machines, {len(names)} inputs, {len(q)} plays; glitch {sum(r['derail'] is not None for r in q)}, usable {sum(r['usable'] for r in q)}")
    print("sound phase after the restart (first 4 reads mod 16):", collections.Counter(str(next(r for r in q if r["i"] == i)["first_reads"][:4]) for i in V).most_common(8))
    print("glitch VI:", collections.Counter(r["derail"][0] if r["derail"] else None for r in q).most_common(8), "buffer 2:", sum(r["derail"] is not None and r["derail"][2] >= "0x1d4000" for r in q))
    win = collections.defaultdict(set)
    for n in names:
        d = {r["i"]: r for r in q if r["name"] == n}
        for i, r in d.items():
            if r["usable"]: win[n].add(i)
        c = collections.Counter((r["derail"][2] if r["derail"] else None, r["flags"], "alive" if r["alive"] else "stops") for r in d.values())
        print(f"{n:8} usable {len(win[n]):2}/{len(d):2}  results {len(c):2}  commonest {c.most_common(1)[0][1]}/{len(d)}  ", [(a, b, x, k) for (a, b, x), k in c.most_common(3)])
    full = [i for i in V if all(any(r["i"] == i and r["name"] == n for r in q) for n in names)]
    left, pick = set(full), []
    while left:
        n = max(names, key=lambda n: len(win[n] & left))
        if not win[n] & left: break
        pick.append((n, len(win[n] & left))); left -= win[n]
    print(f"at least one input works: {len(full) - len(left)} of {len(full)} machines played with all inputs; greedy pack", pick)

