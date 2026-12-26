"""Read-only. Every stray write of every natural (input-only) trigger recorded in runs/rsp_pictures/*.jsonl (power-on replays with real pictures).
Lists targets, whether anything lives there in VCUtM / Castle Grounds, and how the runs ended."""
import collections, glob, json
from rsp_lib import RUNS, symbolize
seen, R = set(), []
for f in glob.glob(str(RUNS / "rsp_pictures/*.jsonl")):
    for l in open(f):
        try: r = json.loads(l)
        except Exception: continue
        k = json.dumps([r["far"], r["odd"][:3]])
        if r["odd"] and k not in seen: seen.add(k); R.append(r)
print("distinct natural triggers", len(R), "alive", sum(r["alive"] for r in R))
T, big, H = collections.defaultdict(list), [], collections.Counter()
first = collections.Counter()
for r in R:
    for d in r["odd"]:
        if d.get("handler"): H[int(d["handler"], 16) & 0xFFC] += 1
        for w in d["writes"]:
            a, sp, ln, cnt = w[:4]
            if cnt > 1: big.append((r["src"], r["line"], hex(a), hex(sp), hex(ln), cnt, d.get("handler"), r["alive"]))
            elif a < 0x400000: T[a, ln].append((r["src"], r["line"], r["alive"], d.get("handler")))
            else: T["out of RDRAM", 0].append(0)
def zone(a):
    for lo, hi, n in ((0, 0x400, "vectors"), (0x400, 0x25C00, "depth buffer"), (0x25C00, 0x5C000, "unused gap"), (0x5C000, 0x1C1000, "main pool"), (0x1C1000, 0x207D00, "heaps, stacks"),
                      (0x207D00, 0x246000, "gfx pools, audio"), (0x246000, 0x38B000, "code and data"), (0x38B000, 0x38F800, "engine data"), (0x38F800, 0x400000, "framebuffers")):
        if lo <= a < hi: return n
Z = collections.Counter()
for (a, n), v in sorted(T.items(), key=lambda q: str(q[0])):
    if a == "out of RDRAM": print("writes out of RDRAM", len(v)); continue
    Z[zone(a)] += 1
    if zone(a) not in ("depth buffer",): print(f"  {a:06x}+{n:x} {zone(a)} {symbolize(a)} x{len(v)} {v[:2]}")
print("distinct small targets by zone", dict(Z))
print("multi-row writes", len(big), collections.Counter(b[:1] + b[1:2] + b[2:4] + b[4:] for b in big).most_common(12))
print("picture handlers", [(hex(k), v) for k, v in H.most_common(40)], "total", sum(H.values()))
print("in 0x258-0x278:", sum(v for k, v in H.items() if 0x258 <= k <= 0x278), "in 0x1ac-0x1d0:", sum(v for k, v in H.items() if 0x1AC <= k <= 0x1D0),
      "in RESAMPLE save 0x878-0xb1c:", sum(v for k, v in H.items() if 0x878 <= k <= 0xB1C), "SAVEBUFF front:", sum(v for k, v in H.items() if k in (0x250, 0x254)))
