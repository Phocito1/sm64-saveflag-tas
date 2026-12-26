"""Read-only replay from power-on: no memory writes, no state loads. Shows what a natural trigger does to the RSP.

    python scripts/rsp_nat_replay.py vk|plain <movie.json> <first_poll> <out_prefix> [after_VIs] [rsp_trace 0|1] [tail buttons hex]
Poll numbers are those of the 1 Key movie; the headset splice adds 59. After the recorded input ends, R stays held.
"""
import json
import sys

build, path, first, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
after = int(sys.argv[5]) if len(sys.argv) > 5 else 240
trace = len(sys.argv) > 6 and sys.argv[6] == "1"
tailval = int(sys.argv[7], 16) if len(sys.argv) > 7 else 0x00100000
if build == "vk":
    import rsp_vk
from n64 import N64, sym  # noqa: E402
from rsp_lib import bitsf, symbolize  # noqa: E402
from tas import Tas  # noqa: E402

SHIFT, FB1 = 59, 0x3B5000
f = open(out + ".txt", "w")


def say(t):
    print(t, file=f, flush=True)


m = N64()
e = Tas.load_movie(path)
n_rec = len(e)
m.movie(e + [tailval] * 3000)
while m.polls < first + SHIFT:
    m.frame()
M, OBJ, TIMER = sym("gMarioStates"), sym("gMarioObject"), sym("gGlobalTimer")
say(f"{build} recorded polls {n_rec}, window opens vi {m.vi} poll {m.polls - SHIFT} timer {m.u32(TIMER)} level {m.s16(sym('gCurrLevelNum'))} "
    f"sound mode {m.u8(sym('gSoundMode'))}")
m.recompiler(cpu=False, rsp=not trace)
pans = []
m.on_cpu([sym("note_set_vel_pan_reverb")], lambda pc: pans.append((bitsf(m.reg(6)), bitsf(m.reg(5)), m.reg(4) & 0xFFFFFFFF)))
ends = dict(e=None)
steps = []


def on_rsp(pc, ins):
    if pc == 0x10C:
        t = m.rsp_reg(2) & 0xFFFF
        if t != LAST.get("t") or t != 0:
            steps.append((m.rsp_tasks, m.rsp_reg(26) & 0xFFFFFFFF, m.rsp_reg(25) & 0xFFFFFFFF, t, m.rsp_reg(28) & 0xFFFFFFFF, m.rsp_reg(27) & 0xFFFFFFFF))
        LAST["t"] = t


LAST = {}
if trace:
    m.on_rsp(on_rsp)
m.dma_log(True)
seen, last_t, frozen, odd_first, shots = set(), None, 0, None, 0
for v in range(100000):
    steps.clear()
    pre = m.rdram(FB1, 0x25800)
    m.frame()
    log = m.dma_log(True)
    t = m.u32(TIMER)
    frozen = frozen + 1 if t == last_t else 0
    last_t = t
    bad = [p for p in pans if p[0] <= -0.1]
    longs = [i for i, x in enumerate(log) if x[4]]
    if bad or longs or odd_first is not None and v < odd_first + 40 or m.polls - SHIFT > first and v % 20 == 0:
        o = m.u32(OBJ)
        say(f"vi {m.vi} poll {m.polls - SHIFT} timer {t} act {m.u32(M + 12):08x} obj-cam ({m.f32(o + 0x54):.0f},{m.f32(o + 0x58):.0f},{m.f32(o + 0x5c):.0f}) "
            f"bad notes {len({p[2] for p in bad})} pan {sorted({round(p[0], 3) for p in bad})[:4]} long {len(longs)} tasks {m.rsp_tasks} pc {m.rsp_reg(32):03x} halted {m.rsp_reg(33)}")
    if longs:
        if odd_first is None:
            odd_first = v
        i = longs[0]
        for x in log[max(0, i - 6):i + 60]:
            say(f"    task {x[7]} dma {'W' if x[0] else 'R'} {x[1]:06x} dmem {x[2]:04x} len {x[3] + 8:x} rows {x[4] + 1} skip {x[5]:x} pc {x[6]:03x}"
                + (f" LASTROW {x[1] + x[4] * (x[3] + 8 + x[5]):06x}" if x[4] else ""))
        for x in log[i:]:
            if x[4] == 255 and x[2] == 0x380:
                r = x[1] + 255 * (x[3] + 8 + x[5])
                if FB1 <= r < FB1 + 0x25000:
                    say(f"    row {r:06x} line {(r - FB1) // 640} x {(r - FB1) % 640 // 2} before {pre[r - FB1:r - FB1 + 16].hex()} after {m.rdram(r, 16).hex()}")
                break
        if build == "vk" and shots < 3:
            shots += 1
            for b in range(3):
                rsp_vk.png(f"{out}_vi{m.vi}_fb{b}.png", 320, 240, rsp_vk.rgb16(m.rdram(0x38F800 + b * 0x25800, 0x25800)))
            w, h, img = m.image()
            open(f"{out}_vi{m.vi}_rdram.bin", "wb").write(m.rdram())
    for s in [s for s in steps if s[3] not in NORMAL][:12] if trace and (NORMAL := {0x1118, 0x1470, 0x11dc, 0x1b38, 0x1214, 0x187c, 0x1254, 0x12d0, 0x12ec, 0x1328, 0x140c, 0x1294, 0x1e24, 0x138c, 0x170c, 0x144c}) and bad + longs else []:
        say(f"      dispatch task {s[0]} cmd {s[1]:08x} {s[2]:08x} target {s[3]:04x} r28 {s[4]:x} r27 {s[5]:x}")
    pans.clear()
    if odd_first is not None and v >= odd_first + after:
        break
    if frozen > 120 or m.polls - SHIFT > first + 400:
        break
say(f"END vi {m.vi} poll {m.polls - SHIFT} timer {m.u32(TIMER)} frozen for {frozen} VIs level {m.s16(sym('gCurrLevelNum'))} odd first at step {odd_first}")
