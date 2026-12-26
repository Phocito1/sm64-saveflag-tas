"""Read the output of rsp_targets.py: which handler addresses end cleanly, which write, and what decides the write address.

    python scripts/rsp_targets_stats.py <file.json>
"""
import collections
import json
import sys


def ranges(v):
    out = []
    for a in v:
        if out and a == out[-1][1] + 4:
            out[-1][1] = a
        else:
            out.append([a, a])
    return " ".join(f"{a:03x}-{b:03x}" if a != b else f"{a:03x}" for a, b in out)


if __name__ == "__main__":
    j = json.load(open(sys.argv[1]))
    by = collections.defaultdict(dict)
    for t, name, done, writes, reads, info in j["out"]:
        by[t][name] = (done, writes, reads, info)
    names = list(next(iter(by.values())))
    rnd = [n for n in names if n.startswith("rand")]
    print("row", hex(j["meta"][0]), "list end", hex(j["meta"][1]), "targets", len(by))
    for n in names:
        v = [by[t][n] for t in by if n in by[t]]
        print(f"{n:6s} task ended {sum(q[0] for q in v)} of {len(v)}, ended with no further DMA {sum(q[0] and not q[1] and not q[2] for q in v)}, "
              f"with a write {sum(bool(q[1]) for q in v)}, ended after a write {sum(q[0] and bool(q[1]) for q in v)}")
    s24 = lambda v: v & 0xFFFFF8


    def source(w, info):
        a, p = w[0] & 0xFFFFF8, info["pix"]
        c = {"w1+seg": s24((info["w1"] & 0xFFFFFF) + info["seg"]), "w1": s24(info["w1"]), "dmem fd0": s24(info["fd0"]),
             "handler pixel": s24((p ^ 0x8000) - 0x8000 & 0xFFFFFF)}
        return next((k for k, v in c.items() if v == a), "other")


    groups = collections.defaultdict(list)
    for t in sorted(by):
        r = [by[t][n] for n in rnd]
        clean = sum(q[0] for q in r)
        src = collections.Counter(source(q[1][0], q[3]) for q in r if q[1])
        groups[(clean == len(r), clean == 0, tuple(sorted(src)))].append((t, clean, dict(src), collections.Counter((q[1][0][1], q[1][0][2] + 8) for q in r if q[1]).most_common(2)))


    print("always clean with random pixels:", ranges([t for t in sorted(by) if all(by[t][n][0] for n in rnd)]))
    print("clean in every fill tested:", ranges([t for t in sorted(by) if all(q[0] for q in by[t].values())]))
    print("never clean with random pixels:", ranges([t for t in sorted(by) if not any(by[t][n][0] for n in rnd)]))
    for k, v in sorted(groups.items(), key=lambda q: -len(q[1])):
        if k[2]:
            print("address from", k[2], "clean", "always" if k[0] else "never" if k[1] else "sometimes", len(v), "targets:", ranges([q[0] for q in v]))
            for q in v[:3]:
                print("    ", hex(q[0]), "clean", q[1], q[2], "dmem,len", [(hex(a), hex(b), n) for (a, b), n in q[3]])
