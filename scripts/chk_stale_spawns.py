"""CHECKER for H-0004 (source only, L1). Model names used by code the investigator's audit skipped (Mario and the particle
table), against what every level loads."""
import contextlib
import io
import re

with contextlib.redirect_stdout(io.StringIO()):
    import stale_audit as A

names = {}
for p in sorted((A.R / "src/game").rglob("*.c")):
    if p.name.startswith(("mario", "object_list_processor", "interaction", "level_update", "area", "object_collision")):
        for n in re.findall(r"\bMODEL_\w+", A.rd(p)):
            names.setdefault(n, set()).add(p.name)
for n, f in sorted(names.items()):
    i = A.MODEL.get(n)
    miss = [lv for lv in A.levels if i and i not in A.loaded[lv]]
    print(n, hex(i) if i is not None else None, sorted(f), "persistent" if i in A.PERSIST else f"not loaded in {miss}")
