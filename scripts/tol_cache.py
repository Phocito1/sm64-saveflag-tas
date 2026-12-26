"""RESEARCH ONLY (L2). Does an RSP-time write to a tolerant target land, or does the CPU data cache lose it?
The CPU is sampled at calls of often used functions (interpreter) while the RSP runs an audio task. Position in the command list = RSP register $28.
Part 1: is the target line resident, and dirty? Part 2: write junk through the uncached alias, as the DMA would, in the last tenth of the list (a derail
happens at the list end) and check three video frames later what CPU and RDRAM hold.

    python scripts/tol_cache.py <VIs> <trials>
"""
import collections
import random
import struct
import sys

import m64lib
from n64 import N64, sym

VIS, TRIALS = int(sys.argv[1]), int(sys.argv[2])
# name -> (address of the word to look at, word that shows whether the line is dirty)
LINES = {"32D58C gDebugLevelSelect": 0x8032D58C, "207708 save flags": 0x80207708, "207710 course stars": 0x80207710,
         "32DDF4 gCurrSaveFileNum": 0x8032DDF4, "33B250 sDelayedWarpOp": 0x8033B250, "33B178 Mario action": 0x8033B178}
HOOKS = [sym(s) for s in ("find_floor_from_list", "alloc_display_list", "mtxf_mul", "note_set_vel_pan_reverb", "cur_obj_update", "geo_process_node_and_siblings",
                          "find_wall_collisions", "sins", "osRecvMesg", "osSendMesg", "synthesis_process_notes", "sequence_channel_process_script",
                          "osSpTaskYielded", "send_display_list", "update_camera", "bhv_cmd_call_native", "vec3f_copy", "__osDisableInt") if s in
         __import__("n64").symbols()]
ACT, AUD = sym("gActiveSPTask"), sym("sCurrentAudioSPTask")
m = N64()
e = m64lib.headset()
m.movie(e)
while m.polls < 2250:
    m.frame()
base = m.save()
rd = lambda a: struct.unpack(">I", m.rdram(a & 0x7FFFFC, 4))[0]


def line(a):
    """(resident, dirty) of the 16-byte line of a cached address."""
    a &= ~15
    c = [m.u32(a + 4 * i) for i in range(4)]
    r = [rd(a + 4 * i) for i in range(4)]
    m.w32(a | 0x20000000, r[0] ^ 0x5A5A5A5A)
    res = m.u32(a) == c[0]
    m.w32(a | 0x20000000, r[0])
    return res, res and c != r


def progress():
    """Tenth of the audio command list the RSP is in, or None."""
    t = m.u32(ACT)
    if not t or t != m.u32(AUD) or m.rsp_reg(33):
        return None
    a, n = m.u32(t + 0x30) & 0xFFFFFF, m.u32(t + 0x34)
    p = (m.rsp_reg(28) & 0xFFFFFF) - a
    return min(9, 10 * p // n) if n and 0 <= p <= n else None


stat = collections.defaultdict(lambda: [0, 0, 0])


def look(pc):
    k = progress()
    if k is None:
        return
    for n, a in LINES.items():
        r, d = line(a)
        q = stat[n, k]
        q[0] += 1
        q[1] += r
        q[2] += d


m.recompiler(cpu=False, rsp=True)
m.on_cpu(HOOKS, look)
m.frame(VIS)
print("part 1: samples / resident / dirty, per tenth of the audio list")
for n in LINES:
    print(f"  {n:26s}", " ".join(f"{stat[n, k][0]}/{stat[n, k][1]}/{stat[n, k][2]}" for k in range(10)))
R, res = random.Random(4), collections.defaultdict(collections.Counter)
for n, a in list(LINES.items())[:5]:
    for i in range(TRIALS):
        m.on_cpu([], None)
        m.load(base)
        m.movie(e)
        m.recompiler(cpu=True, rsp=True)
        m.frame(R.randrange(1, 40))
        m.recompiler(cpu=False, rsp=True)
        done, want = [None], 0x19 if n.startswith("33B250") else 0x01000000 | R.getrandbits(24)

        def inject(pc):
            if done[0] is None and progress() == 9:
                done[0] = line(a)
                m.w32(a | 0x20000000, want)
        m.on_cpu(HOOKS, inject)
        for _ in range(12):
            m.frame()
            if done[0] is not None:
                break
        m.on_cpu([], None)
        m.recompiler(cpu=True, rsp=True)
        m.frame(3)
        c = res[n]
        if done[0] is not None:
            c["injected"] += 1
            c["line was resident"] += done[0][0]
            c["line was dirty"] += done[0][1]
            c["CPU sees it"] += m.u32(a) == want
            c["RDRAM holds it"] += rd(a) == want
print("part 2: junk written in the last tenth of the audio list, checked 3 video frames later")
for n, c in res.items():
    print(" ", n, dict(c))
