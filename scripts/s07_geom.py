"""S-07 offline: static floors of the Vanish Cap level near the elevator top (-774), and where the long jump chain ended in all S-05 heads."""
import collections, glob, json, sys
sys.path.insert(0, r"C:\data\N64\search")
from mov_geom import Level
g = Level("vcutm", 1)
print("death plane", [(t.v) for t in g.floors if "DEATH" in (t.type or "")])
for t in g.floors:
    ys = [p[1] for p in t.v]
    if min(ys) <= -640 and max(ys) >= -900 and "DEATH" not in t.type and t.n[1] > 0.8:
        print(t.type, t.v, "ny %.3f" % t.n[1])
ends = collections.Counter()
for f in glob.glob(r"C:\data\N64\runs\su\chain*.json"):
    for q in json.load(open(f)):
        ends[round(q["end"][0]), round(q["end"][2])] += 1
print(len(ends), "end places; z range", min(k[1] for k in ends), max(k[1] for k in ends))
print(sorted(ends.items(), key=lambda q: -q[0][1])[:15])
print(sorted(ends.items(), key=lambda q: q[0][1])[:5])
