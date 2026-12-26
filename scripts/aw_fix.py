"""S-04: check two table rows of the report and correct its numbers."""
import collections
import json
import pathlib
c = collections.Counter()
for l in open("runs/aw/single.out.0"):
    r = json.loads(l)
    c[r["derail"] is not None, any(w[0] == "0x2076f0" for w in r.get("w", [])), r.get("flags"), str(r.get("second", {}).get("read"))[:24]] += 1
for k, v in c.most_common():
    print(v, k)
p = pathlib.Path("research/S-04-after-write.md")
t = p.read_text(encoding="utf-8")
for a, b in (("26 to 54 % end quickly", "23 to 53 % end by themselves within 400,000 RSP steps"),
             ("21 at 0x2076F0: none goes on", "21 at 0x2076F0. The two with a door bit and a quick second task by the model were watched: both stop")):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
p.write_text(t, encoding="utf-8")
