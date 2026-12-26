"""Which (level, area) can be reached without a key, if Mario may stand anywhere and use any warp node of any area of the level he is in?

    python scripts/seq_closure.py
Deliberately too generous: star doors, walls, water, act rules and node objects are ignored, areas of one level can always be swapped, and pause exit
works everywhere. Only the key test of interaction.c:905-943 is kept: castle area 1 nodes 03/04 need key 2, nodes 05/06 need key 1.
So "not reachable" here is a proof from the source (L1), while "reachable" is not.
"""
from seq_lib import LEVELS, legal_edges
from seq_graph import parse

BACK = {v: k for k, v in LEVELS.items()}
edges = legal_edges()
paint = parse()


def nodes(name, area):
    a = paint[name][area]
    for k, v in a["warp"].items():
        yield k, v
    for k, v in a["paint"].items():
        yield ("p", k), v


from seq_lib import NAME  # noqa: E402


def reach(start, key1, key2, banned=()):
    seen, todo, via = {start}, [start], {}
    while todo:
        lv, ar = todo.pop(0)
        name = BACK[lv]
        out = [((6, 1), "pause exit")] if lv not in (6, 16, 26) else []
        out += [((lv, a), "area swap") for a in paint[name] if lv != 6]
        for k, v in nodes(name, ar):
            if (lv, ar) == (6, 1) and (k in (3, 4) and not key2 or k in (5, 6) and not key1):
                continue
            out.append(((NAME[v[0]], int(v[1])), k))
        for t, how in out:
            if t not in seen and t[0] not in banned:
                seen.add(t)
                via[t] = ((lv, ar), how)
                todo.append(t)
    return seen, via


def path(via, t):
    p = [t]
    while p[0] in via:
        p.insert(0, via[p[0]][0])
    return " > ".join(f"{BACK[a]}:{b}" for a, b in p)


if __name__ == "__main__":
    for k1, k2 in ((0, 0), (1, 0), (0, 1)):
        s, via = reach((16, 1), k1, k2)
        miss = [f"{BACK[l]}:{a}" for l in BACK if BACK[l] in paint for a in paint[BACK[l]] if (l, a) not in s]
        print(f"key1 {k1} key2 {k2}: {len(s)} places, NOT reachable: {miss}")
        for t in ((33, 1), (6, 2), (21, 1), (34, 1)):
            print("   ", BACK[t[0]], t[1], path(via, t) if t in s else "unreachable")
    print("every node that leads into castle area 2, bits or bowser_3:")
    for name in paint:
        if name == "_mario":
            continue
        for a in paint[name]:
            for k, v in nodes(name, a):
                if (NAME[v[0]], int(v[1])) in ((6, 2), (21, 1), (34, 1)):
                    print(f"    {name}:{a} node {k if isinstance(k, tuple) else format(k, '02X')} -> {v[0]} {v[1]}")
    s, via = reach((6, 3), 0, 1)
    print("after key 2, from the basement:", path(via, (34, 1)))
