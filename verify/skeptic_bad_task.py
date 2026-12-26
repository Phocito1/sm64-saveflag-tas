"""Read-only: compare the DMA writes of the derailed audio task with those of ordinary audio tasks, and check how the
game goes on afterwards. Uses the same minimal binding as skeptic_replay.py (no writes, no states).
    python verify/skeptic_bad_task.py <log>"""
import collections
import ctypes as C
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
out = open(sys.argv[1], "w")
entries = [int(v, 16) for v in json.loads((ROOT / "runs/trigger_natural.json").read_text())["input"]]
SYM = {}
for line in (ROOT / "external/sm64/build/us/sm64.us.map").read_text().splitlines():
    g = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$", line)
    if g:
        SYM.setdefault(g[2], int(g[1], 16) & 0xFFFFFFFF)
d = C.CDLL(str(ROOT / "external/n64headless/libn64.dll"))
d.n64_polls.restype = C.c_uint64
d.n64_r32.restype = C.c_uint32
assert d.n64_init(str(ROOT / "roms/baserom.us.z64").encode(), str(ROOT / "external/ares-src/mia/Firmware/Nintendo 64").encode(), b"", 0, 1) == 0
d.n64_movie((C.c_uint32 * len(entries))(*entries), len(entries))
while d.n64_polls() < 2400:
    d.n64_frame()
d.n64_dma_log(1)
tasks = collections.OrderedDict()
while d.n64_polls() < 2490:
    d.n64_frame()
    n = d.n64_dma_count()
    b = (C.c_uint32 * (8 * max(n, 1)))()
    d.n64_dma_get(b)
    d.n64_dma_log(1)
    for i in range(n):
        e = tuple(b[i * 8:i * 8 + 8])
        tasks.setdefault(e[7], []).append(e)


def region(a):
    v, best = a | 0x80000000, None
    for n, s in SYM.items():
        if s <= v and (best is None or s > SYM[best]):
            best = n
    return f"{best}+{v - SYM[best]:x}"


# audio tasks read their command list to DMEM 0x380 in chunks of up to 0x140 bytes
audio = [t for t, es in tasks.items() if any(not e[0] and e[2] == 0x380 and e[3] == 0x138 for e in es)
         and not any(e[3] >= 0x400 and not e[4] for e in es)]
bad = [t for t, es in tasks.items() if any(e[4] for e in es)]
print("tasks", len(tasks), "audio-like", len(audio), "bad", bad, file=out)
good = set()
for t in audio:
    if t not in bad and t < bad[0]:
        good |= {(e[1], e[3]) for e in tasks[t] if e[0]}
for t in [x for x in audio if bad[0] - 12 < x < bad[0] + 12]:
    w = [e for e in tasks[t] if e[0]]
    r = [e for e in tasks[t] if not e[0]]
    lists = [e for e in r if e[2] == 0x380]
    print(f"task {t}{' BAD' if t in bad else ''}: reads {len(r)} writes {len(w)} list chunks {len(lists)} "
          f"writes not seen in earlier audio tasks {sum((e[1], e[3]) not in good for e in w)}", file=out)
es = tasks[bad[0]]
print("full DMA list of the bad task:", file=out)
for e in es:
    print(f"{'W' if e[0] else 'R'} {e[1]:06x} {region(e[1])} sp {e[2]:04x} len {e[3]:03x} count {e[4]} skip {e[5]:03x} pc {e[6]:03x}"
          f"{' NEW' if e[0] and (e[1], e[3]) not in good else ''}", file=out)
