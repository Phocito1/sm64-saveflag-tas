import json
from collections import Counter
P = json.load(open(r"C:\data\N64\runs\mov_vc_plans.json"))
print(len(P), Counter((q["p"], q["k"], q["leg2_poll"]) for q in P))
a = [(i, q) for i, q in enumerate(P) if q["x3"] <= -79900]
b = [(i, q) for i, q in enumerate(P) if -92000 <= q["x3"] <= -79900 or -92000 <= q["x"] <= -79900]
for n, l in (("sound can start on the frame after leg 2", a), ("index -1 window", b)):
    print(n, len(l))
    for i, q in l[:14]:
        print(i, {k: q[k] for k in ("p", "k", "yaw1", "yaw2", "x", "x3", "x4", "n3", "n4", "leg2_poll")})
