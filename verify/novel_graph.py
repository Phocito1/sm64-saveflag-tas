"""Read-only, own parser: which levels/areas can be entered without key 2 according to every *WARP* line in external/sm64/levels/*/script.c?
Differs from scripts/seq_closure.py: plain regex, no version handling (all versions' lines are kept, so it is more generous), every line is attributed to the AREA above it,
areas of a level merge, castle rooms merge except area 2, and only castle nodes 03/04 are blocked. Positive control: unblocking them must open the top."""
import pathlib, re, collections
R = pathlib.Path("external/sm64/levels"); L = {"LEVEL_CASTLE": "castle_inside", "LEVEL_CASTLE_GROUNDS": "castle_grounds", "LEVEL_CASTLE_COURTYARD": "castle_courtyard"}
g = collections.defaultdict(list); n = 0
for f in R.glob("*/script.c"):
    t = re.sub(r"/\*.*?\*/|//[^\n]*", "", f.read_text(errors="replace"), flags=re.S); name = f.parent.name
    # inline every linked sub-script at its JUMP_LINK, so that all lines stand after their AREA
    arr = {m[1]: m[2] for m in re.finditer(r"LevelScript (\w+)\[\]\s*=\s*\{(.*?)\n\};", t, re.S)}
    main = "".join(b for k, b in arr.items() if k.startswith("level_") and "entry" in k)
    for _ in range(4): main = re.sub(r"JUMP_LINK\(\s*(\w+)\s*\)", lambda q: arr.get(q[1], ""), main)
    t = main; pos = [(m.start(), int(m[1])) for m in re.finditer(r"\bAREA\(\s*(\d+)", t)]
    for m in re.finditer(r"\b(?:PAINTING_)?WARP_NODE\(\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)", t):
        a = [q for p, q in pos if p < m.start()]
        src = (name, a[-1] if a else None) if name == "castle_inside" else (name, 0)
        d = L.get(m[2], m[2].replace("LEVEL_", "").lower()); dst = (d, int(m[3], 0)) if d == "castle_inside" else (d, 0)
        g[src].append((m[1], m[0].startswith("P"), dst)); n += 1
print("warp lines", n, "castle areas parsed", {k: len(v) for k, v in g.items() if k[0] == "castle_inside"})
def go(block):
    seen, todo = set(), [("castle_grounds", 0)]
    while todo:
        s = todo.pop()
        if s in seen: continue
        seen.add(s)
        if s[0] not in ("castle_inside", "castle_grounds", "castle_courtyard"): todo.append(("castle_inside", 1))
        for node, paint, d in g[s]:
            if block and s == ("castle_inside", 1) and not paint and re.fullmatch(r"(WARP_NODE_|0x)0?[34]", node): continue
            todo.append(d)
    return seen
for b in (True, False):
    s = go(b); print("nodes 03/04 blocked" if b else "unblocked (control)", len(s), {k: k in s for k in (("castle_inside", 2), ("bits", 0), ("bowser_3", 0), ("bowser_2", 0))})

