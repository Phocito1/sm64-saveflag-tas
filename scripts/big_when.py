"""Read-only, input-only states. When does the RSP list-end read happen relative to the game thread? If the game thread sleeps in display_and_vsync,
the first pool data it reads after a big write is the level script command. Uses the survivor and four other natural triggers (vk, power-on)."""
import json, sys
import rsp_vk  # noqa
import m64lib
from big_lib import RUNS, SHIFT, THREADS, near
from n64 import N64, sym
i = int(sys.argv[1])
t = json.loads((RUNS / "mov_vc_trigger_list.json").read_text())["triggers"][i]
m = N64(); m.movie(m64lib.headset()[:2249] + [int(v, 16) for v in t["tail"]] + [0x00100000] * 2000)
while m.polls < t["first_bad"][0] + SHIFT - 1: m.frame()
m.recompiler(cpu=True, rsp=False)
out = []
def rsp(pc, ins):
    if (ins >> 26) == 0x10 and (ins >> 21 & 31) == 4 and (ins >> 11 & 31) == 2 and m.rsp_reg(ins >> 16 & 31) >> 12 & 0xFF == 255 and len(out) < 1:
        g = THREADS["game"]; out.append(1)
        print("trigger", i, "vi", m.vi, "cpu pc", near(m.reg(32) & 0xFFFFFFFF), "game thread state", m.u16(g + 0x10), near(m.u32(g + 0x11C)),
              "ra chain", [near(m.u32(m.u32(g + 0xF4) + o)) for o in range(0, 0xA0, 4) if 0x80246000 <= m.u32(m.u32(g + 0xF4) + o) < 0x8038B000][:5],
              "audio", m.u16(THREADS["audio"] + 0x10), near(m.u32(THREADS["audio"] + 0x11C)), "timer", m.u32(sym("gGlobalTimer")), flush=True)
m.on_rsp(rsp)
for _ in range(12):
    m.frame()
    if out: break
