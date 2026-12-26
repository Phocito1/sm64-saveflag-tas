"""Warp graph of the US game, read from external/sm64/levels/*/script.c. Source reading only (L1).

    python scripts/seq_graph.py > runs/seq_graph.txt
Lists, per level and area: warp nodes, objects that carry a node id, painting warps, and which of 0xF0 (star), 0xF1 (death),
0xF2 and 0xF3 (warp floor) exist. A missing node means area_get_warp_node() returns NULL (area.c:149).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1] / "external/sm64"
NUM = {"WARP_NODE_SUCCESS": 0xF0, "WARP_NODE_DEATH": 0xF1, "WARP_NODE_TOTWC": 0xF2, "WARP_NODE_WARP_FLOOR": 0xF3}


def strip(t):
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    return re.sub(r"//[^\n]*", "", t)


def ver(t):
    """Keep US branches of simple version #ifs."""
    out, stack = [], []
    for line in t.splitlines():
        s = line.strip()
        if s.startswith("#if"):
            stack.append("VERSION_JP" not in s and "VERSION_EU" not in s and "VERSION_SH" not in s if "ifndef" not in s
                         else "VERSION_US" not in s)
        elif s.startswith("#else"):
            stack[-1] = not stack[-1]
        elif s.startswith("#endif"):
            stack.pop()
        elif all(stack):
            out.append(line)
    return "\n".join(out)


def node(s):
    s = s.strip()
    if s in NUM:
        return NUM[s]
    m = re.match(r"WARP_NODE_([0-9A-F]{2})$", s)
    return int(m[1], 16) if m else int(s, 0) if re.match(r"(0x)?[0-9A-Fa-f]+$", s) else s


def calls(body):
    """Yield (name, args) for every macro call at the top level of an array body."""
    i = 0
    for m in re.finditer(r"([A-Z][A-Z0-9_]+)\s*\(", body):
        if m.start() < i:
            continue
        d, j = 1, m.end()
        while d:
            d += {"(": 1, ")": -1}.get(body[j], 0)
            j += 1
        yield m[1], body[m.end():j - 1]
        i = j


def split(a):
    out, d, cur = [], 0, ""
    for c in a:
        d += {"(": 1, ")": -1, "{": 1, "}": -1}.get(c, 0)
        if c == "," and d == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    return out + [cur.strip()]


def parse():
    levels = {}
    for f in sorted((ROOT / "levels").glob("*/script.c")):
        t = ver(strip(f.read_text(encoding="utf8", errors="replace")))
        arr = {m[1]: list(calls(m[2])) for m in re.finditer(r"LevelScript (\w+)\[\]\s*=\s*\{(.*?)\n\};", t, re.S)}
        areas = {}

        def walk(name, area):
            for op, a in arr.get(name, ()):
                a = split(a)
                if op == "AREA":
                    area = int(a[0])
                    areas.setdefault(area, {"warp": {}, "paint": {}, "instant": {}, "obj": [], "mario": None})
                elif op == "END_AREA":
                    area = None
                elif op == "JUMP_LINK" and a[0] in arr:
                    walk(a[0], area)
                elif op == "MARIO_POS":
                    levels.setdefault("_mario", {})[f.parent.name] = a
                elif area is None:
                    continue
                elif op == "WARP_NODE":
                    areas[area]["warp"][node(a[0])] = (a[1], a[2], node(a[3]), a[4])
                elif op == "PAINTING_WARP_NODE":
                    areas[area]["paint"][node(a[0])] = (a[1], a[2], node(a[3]), a[4])
                elif op == "INSTANT_WARP":
                    areas[area]["instant"][a[0]] = a[1:]
                elif op.startswith("OBJECT"):
                    bhv = a[8] if len(a) > 8 else a[-1]
                    if re.search(r"[Ww]arp|Door|Pipe", bhv):
                        areas[area]["obj"].append((bhv, a[1:4], a[7]))
        for n in arr:
            if n.startswith("level_") and n.endswith("_entry"):
                walk(n, None)
        levels[f.parent.name] = areas
    return levels


if __name__ == "__main__":
    lv = parse()
    lv.pop("_mario")
    for name, areas in lv.items():
        for i, a in areas.items():
            miss = [f"{k:02X}" for k in (0xF0, 0xF1, 0xF3) if k not in a["warp"]]
            print(f"{name} area {i}  missing {miss}")
            for k, v in sorted(a["warp"].items()):
                src = [f"{b}@{','.join(p)} [{q}]" for b, p, q in a["obj"] if re.search(rf"WARP_NODE_{k:02X}\b", q)]
                print(f"   node {k:02X} -> {v[0]} area {v[1]} node {v[2] if isinstance(v[2], str) else format(v[2], '02X')} {v[3]}   {src}")
            for k, v in sorted(a["paint"].items()):
                print(f"   paint {k:02X} -> {v[0]} area {v[1]} node {v[2]} {v[3]}")
            for k, v in a["instant"].items():
                print(f"   instant {k} -> {v}")
            sys.stdout.flush()
