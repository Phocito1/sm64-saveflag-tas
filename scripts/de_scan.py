"""S-13, offline: do the 4.17 million different writes of S-10's scan (runs/bs/writes.npy, real pictures, real RSP states, first derailed task) hold one that starts "The End" by the script or by eval_script_op?
Only complete data (up to 32 bytes) is judged. The scan pairs some pictures with list ends of the wrong audio buffer (S-10, section 5)."""
import numpy as np, subprocess
from de_lib import *
import de_scr
w = np.load(ROOT / "runs/bs/writes.npy", mmap_mode="r"); J = json.load(open(ROOT / "runs/bs/scan.json")); d, l, c = w["dram"], w["len"], w["count"] & 0xFF
one = c == 0
print("lengths of single-row writes", collections.Counter(l[one].tolist()).most_common(8))
end = d + l
for name, lo, hi in (("script +0x1C8..0x247", 0x7E3C8, 0x7E448), ("eval_script_op", 0x37E1A0, 0x37E2C4), ("debug byte", 0x32D58C, 0x32D58D), ("test at 0x24AF20", 0x24AF20, 0x24AF28)):
    k = np.nonzero(one & (d < hi) & (end > lo))[0]; print(name, "writes that touch it", len(k), "by length", collections.Counter(l[k].tolist()).most_common(5), "pictures", len(set(w["pic"][k].tolist())))
    if name.startswith("script"):
        r = collections.Counter()
        for i in k:
            q = de_scr.walk(bytes(w["data"][i])[:min(32, int(l[i]))], int(d[i]) - 0x7E200)[0]; r[q] += 1
            if q == "ending": print("   ENDING?", hex(d[i]), int(l[i]), bytes(w["data"][i]).hex(), "picture", J["pics"][w["pic"][i]], "end", hex(w["end"][i]), "write no", w["idx"][i], "why", w["why"][i])
        print("   ", dict(r))
    if name.startswith("eval"): json.dump([(int(d[i]), bytes(w["data"][i])[:min(32, int(l[i]))].hex()) for i in k], open(O / "eval.scan.json", "w"))
