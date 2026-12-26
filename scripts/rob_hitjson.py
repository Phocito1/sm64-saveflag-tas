"""S-03: BizHawk steer HIT lines -> full input files (head + tail).   python scripts/rob_hitjson.py <log> <out prefix> <flags to leave out ..>"""
import json
import sys
sys.path.insert(0, "scripts")
import m64lib
h, n = m64lib.headset()[:2249], 0
for l in open(sys.argv[1]):
    if l.startswith("HIT") and " tail " in l:
        c = l.split()
        fl = c[c.index("flags") + 1]
        if fl in sys.argv[3:]:
            continue
        t = l.split(" tail ")[1].split()
        f = f"{sys.argv[2]}{n}.json"
        json.dump(dict(what="S-03 save block change found from a state in BizHawk", log=sys.argv[1], base=c[1], late=c[3], end=c[c.index("end") + 1] if "end" in c else None, flags=fl, tail=t, input=[f"{v:08x}" for v in h] + t), open(f, "w"))
        print(f, c[1], c[3], fl, "block", c[c.index("block") + 1])
        n += 1
