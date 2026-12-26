"""N-06: late button variants. C-down presses (one poll each, never two polls in a row) in the last polls before the derail; R stays held, the stick is not changed.
    python scripts/pair_late.py <out jobs.jsonl> <in jobs.jsonl> <name[,name..]> <first tail index> <last tail index> <count> <seed>
Every pattern is a set of tail indexes; the same patterns (same seed) are used for every base run, name = <base>+<indexes>."""
import itertools
import json
import random
import sys
CD = 0x0004


def patterns(lo, hi):
    out = []
    for n in range(1, (hi - lo) // 2 + 2):
        for s in itertools.combinations(range(lo, hi + 1), n):
            if all(b - a > 1 for a, b in zip(s, s[1:])):
                out.append(s)
    return out


def press(tail, s, b=CD):
    t = [int(x, 16) for x in tail]
    for q in s:
        t[q] |= b << 16
    return [f"{x:08x}" for x in t]


if __name__ == "__main__":
    out, src, names, lo, hi, count, seed = sys.argv[1], sys.argv[2], sys.argv[3].split(","), *map(int, sys.argv[4:8])
    J = {j["name"]: j for j in map(json.loads, open(src))}
    P = patterns(lo, hi)
    random.Random(seed).shuffle(P)
    with open(out, "a") as f:
        for n in names:
            for s in P[:count]:
                f.write(json.dumps(dict(name=n + "+" + "".join(f"{q}." for q in s).strip("."), base=n, late=s, tail=press(J[n]["tail"], s))) + "\n")
    print("patterns", len(P), "used", min(count, len(P)), "bases", len(names))
