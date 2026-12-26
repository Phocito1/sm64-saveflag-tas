"""RESEARCH ONLY, L2: input-only replay of trigger 11 from power-on with real pictures, then ONE forced step: right before the audio task of
the pan release the note's resample command is replaced by a load of the designed 512 bytes (runs/smp/design.json). Nothing else is written.

    python scripts/smp_design_test.py <force|control> <VIs>
"""
import json
import rsp_vk  # noqa: F401
from smp_lib import *
import m64lib
from n64 import N64, sym

mode, vis = sys.argv[1], int(sys.argv[2])
j = json.loads((ROOT / "runs/smp/design.json").read_text()); pat = bytes.fromhex(j["pattern"]); G, SCR = j["group"], 0x3FF000
t = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())["triggers"][11]
m = N64(); m.movie(m64lib.headset()[:2249] + [int(v, 16) for v in t["tail"]] + [0x00100000] * 40000)
while m.vi < 5013: m.frame()
done = []


def hook(pc):
    d, _ = m.rsp_mem()
    if struct.unpack_from(">I", d, 0xFC0)[0] != 2 or done: return
    a, n = struct.unpack_from(">II", d, 0xFF0)
    if struct.unpack(">II", m.rdram(a + 8 * G, 8)) != (0x08000200, 0x000080ED): return
    done.append((m.vi, m.rsp_tasks + 1))
    if mode == "force":
        for i, v in enumerate((0x08000000, 0x200, 0x04000000, SCR)): m.w32(0xA0000000 + a + 8 * G + 4 * i, v)
        for i in range(0, 0x200, 4): m.w32(0xA0000000 + SCR + i, struct.unpack_from(">I", pat, i)[0])


m.recompiler(cpu=False, rsp=True); m.on_cpu([sym("osSpTaskStartGo")], hook)
P = sym("gMarioStates"); C_ = sym("gCurrCreditsEntry")
for _ in range(12): m.frame()
print(mode, "release task", done, "vi", m.vi, "0x33B250:", m.rdram(0x33B238, 32).hex())
m.recompiler(cpu=True, rsp=True); m.on_cpu([], None); last = None
for k in range(vis // 5):
    m.frame(5)
    s = (m.s16(sym("gCurrLevelNum")), hex(m.u32(P + 0xC)), hex(m.u32(C_)))
    if s != last: print("vi", m.vi, "timer", m.u32(sym("gGlobalTimer")), "level", s[0], "action", s[1], "credits entry", s[2], flush=True); last = s
print("end vi", m.vi, "timer", m.u32(sym("gGlobalTimer")))
