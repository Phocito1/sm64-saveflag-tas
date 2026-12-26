"""Static audit (source only, L1). Which model ids are placed or spawned in a level that never loads them?

    python scripts/stale_audit.py
Placed: level script OBJECT*, macro objects, special objects. Spawned: any MODEL_ name reachable from the behavior's
native functions through the call graph of src/game (over-approximates: every branch counts)."""
import collections
import functools
import pathlib
import re
import subprocess

R = pathlib.Path(__file__).resolve().parents[1] / "external/sm64"
CPP = R.parent / "mips64/bin/mips64-elf-cpp.exe"


def strip(t):
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    return re.sub(r"//[^\n]*", "", t)


def rd(p): return strip(p.read_text(encoding="utf-8", errors="replace"))


# model ids
names = re.findall(r"^#define\s+(MODEL_\w+)\s", (R / "include/model_ids.h").read_text(), re.M)
src = '#include "model_ids.h"\n' + "\n".join(f"@@{n}@@ {n}" for n in dict.fromkeys(names))
out = subprocess.run([str(CPP), "-P", "-I", str(R / "include"), "-DVERSION_US", "-"], input=src, text=True, capture_output=True).stdout
MODEL = {}
for line in out.splitlines():
    m = re.match(r"@@(MODEL_\w+)@@\s*(.*)$", line)
    if m:
        try:
            MODEL[re.sub(r"\s", "", m[1])] = int(eval(m[2]))
        except Exception:
            pass
# cpp expands inside @@..@@ too, so fall back on a direct parse
raw = dict(re.findall(r"^#define\s+(MODEL_\w+)\s+(\S+)", (R / "include/model_ids.h").read_text(), re.M))


def mid(n, depth=0):
    v = raw.get(n)
    if v is None or depth > 5:
        return None
    try:
        return int(v, 0)
    except ValueError:
        return mid(v.strip("()"), depth + 1)


MODEL = {n: mid(n) for n in raw}

# level scripts
glob = rd(R / "levels/scripts.c")


def funcs(t):
    return {m[1]: m[2] for m in re.finditer(r"const LevelScript (\w+)\[\]\s*=\s*\{(.*?)\n\};", t, re.S)}


G = funcs(glob)
LOAD = re.compile(r"LOAD_MODEL_FROM_(?:GEO|DL)\s*\(\s*(MODEL_\w+)|LOAD_MODEL_FROM_GEO_SCALE\w*\s*\(\s*(MODEL_\w+)")


def loads(body, table, seen=()):
    s = {MODEL[a or b] for a, b in LOAD.findall(body)}
    for f in re.findall(r"JUMP_LINK\s*\(\s*(\w+)", body):
        if f in table and f not in seen:
            s |= loads(table[f], table, (*seen, f))
    return s


PERSIST = loads(G["level_main_scripts_entry"].split("FREE_LEVEL_POOL")[0], {})
macro = {}
t = rd(R / "include/macro_presets.inc.c")
mnames = re.findall(r"/\*\s*(macro_\w+)\s*\*/\s*\{\s*(\w+)\s*,\s*(\w+)", (R / "include/macro_presets.inc.c").read_text())
for n, b, mo in mnames:
    macro[n] = (b, mo)
special = {n: (b, mo) for n, mo, b in re.findall(r"\{\s*(special_\w+)\s*,\s*\w+\s*,\s*\w+\s*,\s*(\w+)\s*,\s*(\w+)\s*\}",
                                               rd(R / "include/special_presets.inc.c"))}

# code graph
code = {}
for p in list((R / "src/game").rglob("*.c")):
    t = rd(p)
    for m in re.finditer(r"^(?:[A-Za-z_][\w\s\*]*?)\b(\w+)\s*(?:\([^;{}]*\)\s*|(?:\[[^\]]*\]\s*)+=\s*)\{(.*?)\n\}", t, re.S | re.M):
        code.setdefault(m[1], (p.name, m[2]))
bd = rd(R / "data/behavior_data.c")
BHV = {m[1]: m[2] for m in re.finditer(r"const BehaviorScript (\w+)\[\]\s*=\s*\{(.*?)\n\};", bd, re.S)}
SKIP = {"bhv_mario_update", "execute_mario_action"}


@functools.lru_cache(None)
def reach(name):
    """name -> {(model, via)} and the set of behaviors mentioned, over the call graph."""
    seen, todo, models, bhvs = set(), [(name, name)], {}, set()
    while todo:
        f, chain = todo.pop()
        if f in seen or f in SKIP:
            continue
        seen.add(f)
        body = BHV.get(f) if f in BHV else code[f][1] if f in code else None
        if body is None:
            continue
        for tok in set(re.findall(r"[A-Za-z_]\w+", body)):
            if tok.startswith("MODEL_"):
                models.setdefault(tok, chain)
            elif tok in BHV and tok != f:
                bhvs.add(tok)
                todo.append((tok, chain + ">" + tok))
            elif tok in code and tok not in seen:
                todo.append((tok, chain + ">" + tok))
    return models


levels = sorted(p.parent.name for p in (R / "levels").glob("*/script.c"))
loaded = {}
bad = collections.defaultdict(list)
for lv in levels:
    d = R / "levels" / lv
    t = rd(d / "script.c")
    L = funcs(t)
    table = {**G, **L}
    entry = [b for n, b in L.items() if "INIT_LEVEL" in b]
    ids = set(PERSIST)
    for b in entry:
        ids |= loads(b, table)
    loaded[lv] = ids
    placed = []
    for mo, bh in re.findall(r"OBJECT(?:_WITH_ACTS)?\s*\(\s*(\w+)\s*,.*?(bhv\w+)", t):
        placed.append((mo, bh, "script"))
    for p in d.rglob("*.inc.c"):
        x = p.read_text(errors="replace")
        for n in re.findall(r"MACRO_OBJECT\w*\s*\((?:/\*.*?\*/)?\s*(macro_\w+)", x):
            if n in macro:
                placed.append((macro[n][1], macro[n][0], "macro " + n))
        for n in re.findall(r"SPECIAL_OBJECT\w*\s*\((?:/\*.*?\*/)?\s*(special_\w+)", x):
            if n in special:
                placed.append((special[n][1], special[n][0], "special " + n))
    done = set()
    for mo, bh, how in placed:
        i = MODEL.get(mo)
        if i and i not in ids and (mo, bh) not in done:
            done.add((mo, bh))
            bad[lv].append(("PLACED", f"{i:02x}", mo, bh, how, sum(1 for q in placed if q[:2] == (mo, bh))))
        for sm, via in reach(bh).items():
            j = MODEL.get(sm)
            if j and j not in ids and (sm, bh) not in done:
                done.add((sm, bh))
                bad[lv].append(("SPAWN?", f"{j:02x}", sm, bh, via[-150:]))
print("persistent ids", len(PERSIST), "macro presets", len(macro), "special", len(special), "functions", len(code), "bhv", len(BHV))
for lv in levels:
    print(f"== {lv}: loads {len(loaded[lv]) - len(PERSIST)} ids of its own")
    for b in sorted(bad[lv], key=lambda b: b[0]):
        print("  ", *b)
if __name__ == "__main__":
    import json
    (R.parents[1] / "runs/stale_audit.json").write_text(json.dumps({lv: sorted(loaded[lv]) for lv in levels}))
