"""RESEARCH ONLY (forced state). Force the pan argument of one sound note and watch what the RSP does.

Sets a2 (pan) at note_set_vel_pan_reverb for one frame of notes, in headset mode, then logs RSP DMAs.
    python scripts/pan_probe.py <movie.json> <pan> [vi_after_movie] [hold_calls]
"""
import collections
import struct
import sys

from n64 import N64, sym
from tas import Tas

movie, pan = sys.argv[1], float(sys.argv[2])
wait = int(sys.argv[3]) if len(sys.argv) > 3 else 30
hold = int(sys.argv[4]) if len(sys.argv) > 4 else 1
m = N64()
entries = Tas.load_movie(movie)
m.movie(entries)
while m.polls < len(entries):
    m.frame(10)
m.frame(wait)
print("start vi", m.vi, "sound mode", m.u8(sym("gSoundMode")), "level", m.s16(sym("gCurrLevelNum")),
      "timer", m.u32(sym("gGlobalTimer")))
m.recompiler(cpu=False, rsp=True)
forced = []
bits = struct.unpack(">I", struct.pack(">f", pan))[0]


def hook(pc):
    note = m.reg(4) & 0xFFFFFFFF
    # stereoHeadsetEffects is bit 0x10 of the first byte group; let the game's own test decide.
    if len(forced) < hold:
        forced.append((hex(note), struct.unpack(">f", struct.pack(">I", m.reg(6) & 0xFFFFFFFF))[0]))
        m.set_reg(6, bits)


m.on_cpu([sym("note_set_vel_pan_reverb")], hook)
m.dma_log(True)
tasks0 = m.rsp_tasks
before = m.rdram()
stuck = 0
for i in range(20):
    t = m.rsp_tasks
    m.frame()
    log = m.dma_log(True)
    odd = [e for e in log if e[3] > 0x7F8 or e[4] or (e[0] and not 0x1CE000 <= e[1] < 0x230000 and e[1] < 0x22A000)]
    print(f"vi+{i + 1} tasks+{m.rsp_tasks - tasks0} dmas {len(log)} timer {m.u32(sym('gGlobalTimer'))} "
          f"rspPC {m.rsp_reg(32):03x} halted {m.rsp_reg(33)} forced {len(forced)} odd {len(odd)}")
    for e in odd[:6]:
        print("    %s dram %06x sp %04x len %03x count %d skip %d pc %03x task %d" % (("write" if e[0] else "read ",) + e[1:]))
print("forced", forced[:4])
