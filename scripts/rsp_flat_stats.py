"""Useful flat colours from runs/rsp_flat.json (scripts/rsp_flat.py): which end the task, which write, where.

    python scripts/rsp_flat_stats.py <file.json>
"""
import collections
import json
import sys

rows = json.load(open(sys.argv[1]))
print("values", len(rows), "task ended", sum(r[1] for r in rows))
g = collections.defaultdict(lambda: [0, 0])
for v, done, *_ in rows:
    k = (v >> 11 & 1, v >> 6 & 31)
    g[k][0] += 1
    g[k][1] += done
for r in (0, 1):
    print("R", "odd " if r else "even", "share ended by G:", " ".join(f"{G}:{100 * g[r, G][1] // max(1, g[r, G][0])}" for G in range(32)))
w = [(v, done, wr[0]) for v, done, _, wr, _ in rows if wr]
low = [q for q in w if q[2][0] < 0x400000]
print("with a write", len(w), "below 4 MB", len(low), "of these ended", sum(q[1] for q in low), "at or above 0x8000", sum(q[2][0] >= 0x8000 for q in low))
print("writes at or above 0x8000 and below 4 MB, by 64 KB:", collections.Counter(hex(q[2][0] >> 16) for q in low if q[2][0] >= 0x8000).most_common(20))
print("in 0x33B200-0x33B25F:", [(hex(v), d, [hex(x) for x in a]) for v, d, a in low if 0x33B200 <= a[0] < 0x33B260])
quiet = [v for v, done, reads, wr, _ in rows if done and not reads and not wr]
print("ended without any further DMA", len(quiet), "examples (R G B)", [(v >> 11, v >> 6 & 31, v >> 1 & 31) for v in quiet[:: max(1, len(quiet) // 12)]])
for n, v in (("black", 1), ("white", 0xFFFF), ("red", 0xF801), ("grey 16", 16 << 11 | 16 << 6 | 33)):
    print(n, hex(v), [r[1:] for r in rows if r[0] == v])
