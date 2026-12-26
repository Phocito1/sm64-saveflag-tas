"""S-06 offline: what the calibration says. python scripts/sh_look.py"""
import collections, glob, json
import sh_lib as H
from sh_lib import D
ends, sts, pics, writes, odd, n, buf = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
for p in glob.glob(str(D / "calib.*.jsonl")):
    for l in open(p):
        j = json.loads(l)
        n["derails"] += 1
        n["alive"] += j["alive"]
        n["changed"] += j["changed"]
        pics[j["pic"]] += 1
        first = [tuple(x[:3]) for x in j["real"] if x[3] == 0]
        n["first task writes"] += bool(first)
        sim = [tuple(x) for x in j["sim"] or [] if not 0x1C1000 <= x[0] < 0x201000]
        n["sim first write right"] += [x[:3] for x in sim][:1] == first[:1]
        n["sim right, writes"] += bool(first) and sim[:1] == first[:1]
        for x in first[:1]:
            writes[hex(x[0]), x[1], x[2]] += 1
        odd[str([o[:4] for o in j["odd"][:1]])] += 1
for p in glob.glob(str(D / "joint/*.jsonl")):
    for l in open(p):
        for e, k in json.loads(l)["s"]:
            n["sounds"] += 1
            ends[e] += 1
            sts[k] += 1
            buf[e >> 14] += 1
print(dict(n))
print("ends", len(ends), [(hex(e), c, "row %.1f" % ((e + 0x1FD808 - 0x3B5000) / 640)) for e, c in ends.most_common(30)], "range", hex(min(e for e in ends if e)), hex(max(ends)))
print("buffer", {hex(k << 14): v for k, v in buf.items()})
print("states", len(sts), sts.most_common(12))
print("pictures", len(pics), pics.most_common(6))
print("first writes", len(writes), writes.most_common(40))
