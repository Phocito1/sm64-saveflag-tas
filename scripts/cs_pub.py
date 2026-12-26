"""S-17: the published US 1 Key movie (rcombs' US resync, no headset menu) as an input list for cm_play.py"""
import json, pathlib
import m64lib
e = m64lib.load(pathlib.Path("external/movies/us-1key-2016/Super Mario 64 (U) 1key.m64")) if hasattr(m64lib, "load") else None
if e is None: print([n for n in dir(m64lib) if n[0] != "_"]); raise SystemExit
e = e[1] if isinstance(e, tuple) else e; json.dump(dict(note="published US 1 Key movie, as is", input=[f"{v:08x}" for v in e]), open("runs/cs/us1key.json", "w")); print(len(e), "last", max(i for i, v in enumerate(e) if v) + 1)