"""S-11, READ ONLY play from power-on (no forced write): is the cache line of gDebugLevelSelect dirty at the moment when a REAL derailed task writes? For known hits. CPU interpreter from 2 VI before the derail on (needed for the hooks).
    python scripts/ss_when.py <input json> <poll to look at from> [mode rr|ii|ii8]"""
import sys
mode = sys.argv[3] if len(sys.argv) > 3 else "rr"
if mode != "rr":
    import os; os.environ["SS_SET"] = mode; import ss_ii8
from bs_lib import *
import struct
if mode == "rr": n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
HOOKS = [sym(s) for s in ("find_floor_from_list", "alloc_display_list", "mtxf_mul", "note_set_vel_pan_reverb", "cur_obj_update", "geo_process_node_and_siblings", "find_wall_collisions", "sins", "osRecvMesg", "osSendMesg", "sequence_channel_process_script", "vec3f_copy", "__osDisableInt", "osGetTime", "osWritebackDCacheAll", "handle_vblank", "handle_sp_complete", "atan2s", "sqrtf", "guMtxF2L") if s in n64.symbols()]
e = movie(sys.argv[1]); m = N64(); m.movie(e + [0x00100000] * 500)
m.dma_log(True); first = None; p1 = int(sys.argv[2])
while m.polls < p1: m.frame()
st = m.save(); m.dma_log(True)
while not first and m.polls < p1 + 200:
    m.frame()
    if any(x[4] for x in m.dma_log(True)): first = m.vi
print("derail VI", first, "poll", m.polls)
m.load(st); m.movie(e + [0x00100000] * 500); m.dma_log(True)
while m.vi < first - 2: m.frame()
if mode == "rr": m.recompiler(cpu=False, rsp=True)
rd = lambda a: struct.unpack(">I", m.rdram(a & 0x7FFFFC, 4))[0]
def dirty(a): a &= ~15; return [m.u32(0x80000000 | a + 4 * i) for i in range(4)] != [rd(a + 4 * i) for i in range(4)]
names = {v & 0x1FFFFFFF: k for k, v in n64.symbols().items()}; L, q, seen = [], dict(on=0), []
def hook(pc):
    w = []
    for x in m.dma_log(True):
        if x[4]: q["on"] = q["on"] or 1
        if x[4] and x[7] not in seen: seen.append(x[7])
        if x[0] and x[7] in seen and not 0x1C1000 <= x[1] < 0x201000: w.append((seen.index(x[7]) + 1, hex(x[1]), x[3] + 8, x[4]))
    if q["on"]: L.append((m.vi, dirty(0x32D580), len(seen), m.rsp_reg(33), names.get(pc & 0x1FFFFFFF, hex(pc)), w))
m.on_cpu(HOOKS, hook)
while m.vi < first + 4: m.frame()
m.on_cpu([], None); last = None; k0 = 0
for k, x in enumerate(L):
    c = x[0], x[1], x[2]
    if c != last or x[5]:
        print("k", k, "VI", x[0], "DIRTY" if x[1] else "clean", "tasks", x[2], "halted", x[3], x[4], x[5][:4]); last = c
print("moments", len(L))
