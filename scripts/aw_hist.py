"""S-04: who wrote the steering words of the second task, and when. From power-on, input only.  python scripts/aw_hist.py <movie> <log>"""
import json
import sys
import rsp_vk  # noqa: F401
from aw_run import entries
from n64 import N64, sym
job = json.loads(sys.argv[1]) if sys.argv[1].startswith("{") else dict(base=sys.argv[1])
out = open(sys.argv[2], "w")
e, m = entries(job), N64()
m.movie(e)
while m.polls < 2290:
    m.frame()
m.dma_log(True)
HOT = (0x1DB5B0, 0x1DB5D0, 0x1DB800, 0x1DB980)
print("gSynthesisReverb", m.read(sym("gSynthesisReverb"), 0x100).hex(" ", 4), file=out)
print("notes", hex(m.u32(sym("gNotes"))), m.u32(sym("gMaxSimultaneousNotes")), "ai", [hex(m.u32(sym("gAiBuffers") + 4 * k)) for k in range(3)], file=out)
while m.polls < 2312:
    m.frame()
    log = m.dma_log(True)
    w = [(hex(x[1]), hex(x[2]), x[3] + 8, x[4], x[7]) for x in log if x[0] and any(x[1] <= h < x[1] + (x[3] + 8) * (x[4] + 1) for h in HOT)]
    big = [(hex(x[1]), hex(x[2]), x[3] + 8, x[7]) for x in log if x[0] and x[3] + 8 >= 0x100 and 0x1D8000 <= x[1] < 0x207000]
    r = m.rdram(0x1DB400, 0x800)
    print("vi", m.vi, "poll", m.polls, "tasks", sorted({x[7] for x in log}), "writes over hot", w, "big", big[:12], "5b0", r[0x1B0:0x1B8].hex(), "5d0", r[0x1D0:0x1D4].hex(), "800", r[0x400:0x408].hex(), "980", r[0x580:0x584].hex(), file=out)
