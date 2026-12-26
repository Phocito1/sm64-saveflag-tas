"""S-03 step 5: which reserved RSP opcodes and out-of-range addresses does the run's derail use? Power-on, input only, recompilers until shortly before the
derail, then the RSP interpreter with a counting hook (research; the DMA list is checked against the plain run).   python scripts/rob_ops.py <json> <log>"""
import collections
import json
import sys
from rob_lib import console, sym, HEAD, R
import m64lib
j, out = json.load(open(sys.argv[1])), open(sys.argv[2], "w")
e = m64lib.headset()[:HEAD] + [int(v, 16) for v in j["tail"]]
m = console("rr", log=False)
m.movie(e + [R] * 9000)
BADOP = {0x11, 0x13, *range(0x14, 0x20), 0x22, 0x26, 0x2a, *range(0x2c, 0x32), *range(0x33, 0x3a), *range(0x3b, 0x40)}
BADSP = {1, 5, 0xa, 0xb, 0xc, 0xe, 0xf, *range(0x10, 0x20), 0x28, 0x29, *range(0x2c, 0x40)}
BADVU = {*range(0x16, 0x1d), 0x1e, 0x1f, 0x2e, 0x2f, 0x38, 0x39, 0x3a, 0x3b, 0x3c, 0x3d, 0x3e}
cnt, pcs, task = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), [0]
fetch = [0]


def hook(pc, op):
    t = m.d.n64_rsp_tasks()
    o = op >> 26
    k = None
    if o in BADOP:
        k = f"primary {o:02x}"
    elif o == 0 and op & 63 in BADSP:
        k = f"special {op & 63:02x}"
    elif o == 0x12 and op >> 25 & 1 and op & 63 in BADVU:
        k = f"vector {op & 63:02x}"
    if k:
        cnt[t][k] += 1
        pcs[t][f"{pc:03x}:{op:08x}"] += 1
    if pc & 3:
        cnt[t]["pc not a multiple of 4"] += 1
        pcs[t][f"{pc:03x}:{op:08x}"] += 1


while m.polls < 2310:
    m.frame()
m.dma_log(True)
m.recompiler(True, False)
m.on_rsp(hook)
log = []
for i in range(9):
    m.frame()
    log += m.dma_log(True)
odd = collections.OrderedDict()
for x in log:
    if x[4]:
        odd.setdefault(x[7], []).append([hex(v) for v in x[:5]])
print("odd DMAs per task", {k: (len(v), v[:3]) for k, v in odd.items()}, file=out)
for k in odd:
    w = [x for x in log if x[7] == k]
    print("task", k, "DMAs", len(w), "reads beyond 4 MB", sum(x[1] + x[3] >= 0x400000 or x[1] + x[4] * (x[3] + 8 + x[5]) >= 0x400000 for x in w if not x[0]), "writes beyond 4 MB", sum(x[1] >= 0x400000 for x in w if x[0]),
          "writes", [[hex(v) for v in x[:5]] for x in w if x[0]][-4:], "to IMEM", [[hex(v) for v in x[:5]] for x in w if x[2] & 0x1000][-3:], file=out)
print("reserved opcodes per task", {k: dict(v) for k, v in cnt.items()}, file=out)
print("places", {k: dict(v.most_common(12)) for k, v in pcs.items()}, file=out)
print("vi", m.vi, "flags", f"{m.u32(0x80207708):08x}", file=out, flush=True)
m.on_rsp(None)
m.recompiler(True, True)
last = []
while m.vi < 9185:
    m.frame()
    last = m.dma_log(True) or last
cnt.clear()
pcs.clear()
m.on_rsp(hook)
m.recompiler(True, False)
log = []
while m.vi < 9205:
    m.frame()
    log += m.dma_log(True)
print("end of the pause: vi", m.vi, "timer", m.u32(sym("gGlobalTimer")), "last odd DMAs", [[hex(v) for v in x[:5]] + [x[7]] for x in log if x[4]][-3:], file=out)
k = next((x[7] for x in reversed(log) if x[4]), None)
w = [x for x in log if x[7] == k]
i = max((i for i, x in enumerate(w) if x[4]), default=0)
print("after the last one", [[hex(v) for v in x[:5]] for x in w[i:i + 12]], "reserved", dict(cnt.get(k, {})), "places", dict(pcs[k].most_common(12)) if k in pcs else None, file=out, flush=True)
