"""Which objects of the evictable list (OBJ_LIST_UNIMPORTANT) spawn other objects themselves?  Source scan only (L1).
   python scripts/ext_unimportant.py [LIST]"""
import pathlib, re, sys
S = pathlib.Path(r"C:\data\N64\external\sm64"); L = sys.argv[1] if len(sys.argv) > 1 else "OBJ_LIST_UNIMPORTANT"
txt = (S / "data/behavior_data.c").read_text(errors="replace")
src = {p: p.read_text(errors="replace") for p in list((S / "src/game").glob("*.c")) + list((S / "src/game/behaviors").glob("*.c"))}
body = {}
for p, t in src.items():
    for m in re.finditer(r"^(?:static )?[\w\* ]+?\b(\w+)\(([^;{}]*)\)\s*\{(.*?)^\}", t, re.S | re.M): body.setdefault(m[1], (p.name, m[3]))
direct = lambda b: sorted(set(re.findall(r"\b((?:try_to_)?spawn_\w+|cur_obj_spawn\w+|create_\w+|obj_spawn\w+|clear_\w*spawn\w*|cur_obj_shake_screen|obj_explode\w+|try_allocate\w*)\(", b)))
def reach(f, depth=3, seen=None):
    seen = seen if seen is not None else set()
    if f in seen or f not in body or depth < 0: return {}
    seen.add(f); b = body[f][1]; out = {f: direct(b)} if direct(b) else {}
    for g in set(re.findall(r"\b(\w+)\(", b)): out.update(reach(g, depth - 1, seen))
    return out
for m in re.finditer(r"const BehaviorScript (\w+)\[\] = \{(.*?)^\};", txt, re.S | re.M):
    b = m[2]
    if f"BEGIN({L})" not in b: continue
    cmds = re.findall(r"(SPAWN_CHILD\w*|SPAWN_OBJ|SPAWN_WATER_DROPLET)\(([^)]*)\)", b); fn = re.findall(r"CALL_NATIVE\((\w+)\)", b); go = re.findall(r"GOTO\(([^)]*)\)", b)
    r = {}
    for f in fn: r.update({k: v for k, v in reach(f).items() if not re.match(r"(try_to_)?spawn_|create_", k)})
    print(m[1], "| script:", cmds, "| native:", fn, "| spawns:", r, go)
