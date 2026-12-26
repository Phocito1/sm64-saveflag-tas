import time, sys
from bs_lib import *
t = time.time(); m, s, e = state_at("runs/final/saveflag_run_v3_checked.json", 5040); print("made", time.time() - t, m.vi, m.polls, obs(m), hex(m.u32(0x80207708)))
import pickle; pickle.dump((s, e), open(ROOT / "runs/bs/v3_5040.pkl", "wb"))
t = time.time(); last = None
for i in range(400):
    m.frame(); o = obs(m)
    if o != last: print(m.vi, m.polls, m.u32(T), [hex(x) for x in o], m.s16(sym("sDelayedWarpOp")), m.s16(sym("sDelayedWarpTimer"))); last = o
print("400 VI", time.time() - t)
t = time.time(); p = rdram_ptr(m); print("ptr", hex(p), time.time() - t)
# same write to the same code, both ways, code that ran before: warp default case
m.load(s); 
for how in ("bus", "dma"):
    m.load(s); m.frame(2)
    force(m, 0x24A6F0, bytes(0), how, p)
    a = sym("update_hud_values"); print(how, m.u32(sym("gHudDisplay") ), end=" ")
    force(m, a, bytes.fromhex("03e00008000000003c018034"), how, p)    # jr ra at the start of update_hud_values
    m.w16(G + 0xAE, 0x300)            # health
    m.frame(20); print("wedges after health was set to 3:", m.s16(sym("gHudDisplay") + 6), m.rdram(a & 0x7fffff, 8).hex())
