"""RESEARCH ONLY (forced writes, L2). Which words next to gDebugLevelSelect and gCurrSaveFileNum kill the game when junk is written over them?"""
import sys
from tol_lib import *
R = random.Random(3)
L = Lab(("vcutm",))
def go(tag, w, **k):
    q = L.trial("vcutm", w, vis=260, **k)
    print(tag, "DEAD" if q["dead"] else "ok", q["tags"], "file", q["file"], q["path"], q["act"][-1], "stop", q["v"], flush=True)
J = lambda n: R.randbytes(n)
for a in range(0x32D588, 0x32D5D8, 4):
    go(f"word {a:06x}", [(a, J(4))])
for n in (0x10, 0x18, 0x20):
    go(f"588+{n:x}", [(0x32D588, J(n))])
for a in range(0x32DDD8, 0x32DE00, 4):
    go(f"word {a:06x}", [(a, J(4))]); go(f"word {a:06x}", [(a, J(4))])
