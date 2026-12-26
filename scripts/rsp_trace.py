"""RESEARCH ONLY (forced state). Trace the audio RSP task that follows a forced pan.

    python scripts/rsp_trace.py <wait> <pan> <out.txt> [hits] [vis] [max_instr]
Writes: every audio command dispatched, every DMA start, DMEM snapshots at the points that matter, and every
instruction executed outside the normal microcode flow (first max_instr of them).
"""
import collections
import sys

from rsp_lib import Case, RUNS, be32, symbolize
from n64 import sym

wait, pan, out = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
hits = int(sys.argv[4]) if len(sys.argv) > 4 else 4
vis = int(sys.argv[5]) if len(sys.argv) > 5 else 6
cap = int(sys.argv[6]) if len(sys.argv) > 6 else 400
NAMES = ["SPNOOP", "ADPCM", "CLEARBUFF", "ENVMIXER", "LOADBUFF", "RESAMPLE", "SAVEBUFF", "SEGMENT", "SETBUFF",
         "SETVOL", "DMEMMOVE", "LOADADPCM", "MIXER", "INTERLEAVE", "POLEF", "SETLOOP"]
f = open(out, "w")
P = lambda *a: print(*a, file=f)
c = Case(str(RUNS / "castle_headset.json"), wait)
m = c.m
m.recompiler(cpu=False, rsp=False)
calls = c.force(pan, hits)
st = dict(audio=False, cmds=0, derailed=False, n=0, inst=0, prev=None, tasks=0, last=0)
hist, visits = collections.Counter(), collections.Counter()
st['n2'] = 0


def snap(tag):
    d, im = m.rsp_mem()
    P(f"  -- DMEM at {tag}")
    for a, n in ((0x0, 0x30), (0x320, 0x60), (0x360, 0x20), (0x380, 0x140), (0x5C0, 0x40), (0xF90, 0x70)):
        for o in range(a, a + n, 32):
            P(f"     {o:03x}: " + " ".join(f"{be32(d, i):08x}" for i in range(o, min(o + 32, 0x1000), 4)))
    return d


def rsp(pc, ins):
    st["inst"] += 1
    if pc == 0x080:  # microcode entry
        d, _ = m.rsp_mem()
        st["audio"] = be32(d, 0xFC0) == 2 or st["derailed"]
        if st["audio"]:
            st["tasks"] += 1
            P(f"== ucode entry task {m.rsp_tasks} vi {m.vi} header " + " ".join(f"{be32(d, 0xFC0 + 4 * i):08x}" for i in range(16)))
    if not (st["audio"] or st["derailed"]):
        return
    if pc == 0x10C:  # jr $2, after the dispatch table load
        w0, w1 = m.rsp_reg(26), m.rsp_reg(25)
        op, tgt = w0 >> 24 & 0x7F, m.rsp_reg(2) & 0xFFF
        st["cmds"] += 1
        good = op < 16
        P(f"cmd#{st['cmds']} at {m.rsp_reg(29) - 8:04x} {w0:08x} {w1:08x} op {op:02x} {NAMES[op] if good else '??'} -> {tgt:03x} left {m.rsp_reg(30)} list {m.rsp_reg(28):x} {m.rsp_reg(27)}")
        st["w"] = (w0, w1)
        if not good or tgt not in TARGETS:
            if not st["derailed"]:
                st["derailed"] = True
                P("** DERAILED: dispatch target is not a command handler")
                snap("derail")
    if st["derailed"] or pc < 0x80:
        st["n"] += 1
        hist[pc] += 1
        fresh = visits[pc] < 3; visits[pc] += 1
        if pc == 0x10C or pc == 0x080 or pc == 0: visits.clear()
        if fresh and st["n2"] < cap:
            st["n2"] += 1
            P(f"     {pc:03x} {ins:08x}  r1={m.rsp_reg(1):08x} r2={m.rsp_reg(2):08x} r3={m.rsp_reg(3):08x} r7={m.rsp_reg(7):x} r28={m.rsp_reg(28):x} r29={m.rsp_reg(29):x} r30={m.rsp_reg(30):x} r31={m.rsp_reg(31):x}")
    if (ins >> 26) == 0x10 and (ins >> 21 & 31) == 4 and (ins >> 11 & 31) in (2, 3):  # mtc0 RD_LEN / WR_LEN
        w = (ins >> 11 & 31) == 3
        rt = m.rsp_reg(ins >> 16 & 31)
        P(f"   DMA {'WRITE' if w else 'read '} pc {pc:03x} dram r2={m.rsp_reg(2):08x} ({symbolize(m.rsp_reg(2))}) sp r1={m.rsp_reg(1):x} r7={m.rsp_reg(7):x} len {rt:08x}")
    if ins & 0xFC00003F == 0x0000000D:
        P(f"   BREAK pc {pc:03x} vi {m.vi}")
        if st["derailed"]:
            snap("break after derail")


d0 = open(str(RUNS.parent / "external/sm64/build/us/rsp/audio_data.bin"), "rb").read()
TARGETS = {int.from_bytes(d0[0x10 + 2 * i:0x12 + 2 * i], "big") & 0xFFF for i in range(16)}
m.on_rsp(rsp)
m.dma_log(True)
P("dispatch targets", " ".join(f"{NAMES[i]}={int.from_bytes(d0[0x10 + 2 * i:0x12 + 2 * i], 'big') & 0xFFF:03x}" for i in range(16)))
for i in range(vis):
    m.frame()
    P(f"-- end of vi {m.vi} timer {m.u32(sym('gGlobalTimer'))} rsp pc {m.rsp_reg(32):03x} halted {m.rsp_reg(33)} tasks {m.rsp_tasks}")
    for e in m.dma_log(True):
        if st["derailed"]:
            P("   log %s dram %06x sp %04x len %03x cnt %d skip %d pc %03x task %d" % (("WRITE" if e[0] else "read ",) + e[1:]))
P("forced calls", [(hex(x["note"]), round(x["pan"], 3), round(x["vel"], 3), x["forced"]) for x in calls[:40]])
P("derailed instruction histogram", [(hex(k), v) for k, v in hist.most_common(40)])
P("instructions", st["inst"], "derailed", st["n"])
f.close()
print("done", out, "commands", st["cmds"], "derailed", st["derailed"], st["n"], "rsp pc", hex(m.rsp_reg(32)), "halted", m.rsp_reg(33))

