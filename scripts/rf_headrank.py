"""S-12: rank the heads: equal parity and small offset of the length reads against the plain menu in ii. python scripts/rf_headrank.py [settings]"""
import collections, glob, json, sys
S = sys.argv[1].split(",") if len(sys.argv) > 1 else ["rr", "ri"]
H = collections.defaultdict(dict)
for g in glob.glob("runs/rf/heads.*.jsonl"):
    _, s, seed, _ = g.replace("\\", "/").split("/")[-1].split(".")
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l); H[j.get("seed", int(seed)), j["i"]][s] = j
REF = H[1, 0]["ii"]["rd"]


def off(j, ref=None):
    """mean offset in samples, taken in the circle of 16"""
    d = [(a - b) % 16 for a, b in zip(j["rd"], ref or REF)]
    c = max(range(16), key=lambda q: sum(1 for x in d if (x - q) % 16 <= 3))
    v = [((x - c + 6) % 16) - 6 for x in d]
    v = [x for x in v if -3 <= x <= 6]
    return round((c + sum(v) / max(1, len(v)) + 8) % 16 - 8, 1)


if __name__ == "__main__":
    n = collections.Counter(); out = []
    for k, v in sorted(H.items()):
        if any(s not in v for s in S) or any(v[s]["lv"] != 223 or len(v[s]["rd"]) < 80 for s in S):
            continue
        ref = v["ii"]["rd"] if "ii" in v else REF
        t, o = [v[s]["ti"] for s in S], [off(v[s], ref) for s in S]
        n["heads"] += 1; n["parity equal"] += len(set(t)) == 1
        n[tuple(t)] += 1
        out.append((len(set(t)) > 1 or t[0] != 0, max(o) - min(o + [0]) if min(o) < 0 else max(o), k, t, o, [v[s]["vi"] for s in S], sorted(v)))
    out.sort(key=lambda x: x[:3])
    print(dict((str(a), b) for a, b in n.items()))
    for x in out[:40]:
        print(x)
