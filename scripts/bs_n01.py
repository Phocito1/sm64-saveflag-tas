"""S-10, RESEARCH ONLY (forced writes, L2): same 32 real junk bytes over 0x32D588 in the state N-01 used (US 1 Key movie, poll 2255) with N-01's own trial code (scripts/tol_lib.py). N-01 saw 8 of 8 die."""
import json, sys
from tol_lib import *
pool = [bytes.fromhex(x) for x in json.load(open(ROOT / "runs/bs/pool.json"))][5000:5012]
L = Lab(("vcutm",)); print("control", L.ctl["vcutm"]["path"], "dead", L.ctl["vcutm"]["dead"])
for d in pool:
    r = L.trial("vcutm", [(0x32D588, d)]); print(d.hex(), r["tags"], "dead", r["dead"], r["path"], r["act"], r["v"], flush=True)
for w0 in range(0, 32, 4):
    r = L.trial("vcutm", [(0x32D588 + w0, pool[0][w0:w0 + 4])]); print("word", hex(0x32D588 + w0), r["tags"], "dead", r["dead"], r["path"], flush=True)
