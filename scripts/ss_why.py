"""S-11 diagnosis, RESEARCH ONLY: why do the ii8 hits stop?  python scripts/ss_why.py <hits file> <line number>  (SS_SET=ii8)
Plays from power-on to just before the derail, then repeats the last part unchanged and with some of the 8 written words put back one frame later."""
import os; os.environ.setdefault("SS_SET", "ii8")
import ss_ii8, json, sys, bisect, n64, struct
from n64 import N64, sym
from ss_scan import O
from pathlib import Path
PB = json.load(open("runs/su/prefix_best.json")); HEADIN, HN = PB["input"], PB["base"] + 53
j = [json.loads(l) for l in open(sys.argv[1])][int(sys.argv[2])]; e = [int(v, 16) for v in (HEADIN + ["00000000"] * 60)[:HN] + j["tail"]]
E = e + [0x00100000] * 4000; m = N64(); m.movie(E); print("hit", j["pic"], j["st"], "first", j["first"], flush=True)
while m.vi < j["first"] - 4: m.frame()
base = m.save(); m.save(); print("at", m.vi, "polls", m.polls, flush=True)
names = sorted((v, k) for k, v in n64.symbols().items() if 0x80200000 <= v < 0x80400000); keys = [v for v, _ in names]
def nm(a): i = bisect.bisect_right(keys, a) - 1; return f"{names[i][1]}+{a - names[i][0]:x}" if i >= 0 else hex(a)
def th(t): t = sym(t); return dict(state=m.u16(t + 0x10), pri=m.u32(t + 4), pc=nm(m.u32(t + 0x11C)), ra=nm(m.u32(t + 0x104)), q=nm(m.u32(t + 8)), cause=hex(m.u32(t + 0x120)), badv=hex(m.u32(t + 0x124)))
def go(label, back, forward=45, log=False):
    m.load(base); m.movie(E); m.dma_log(True); old = [m.u32(0x8032D588 + 4 * i) for i in range(8)]; hit = None; T = m.u32(sym("gGlobalTimer")); last = m.vi; sel = None; tr = []
    while m.vi < j["first"] + forward + 230 and m.vi - last < 45:
        m.frame(); w = [x for x in m.dma_log(True) if x[0] and 0x32D580 <= x[1] < 0x32D5A8]
        if w and not hit:
            hit = m.vi
            for i in back: m.w32(0x8032D588 + 4 * i, old[i])
        t = m.u32(sym("gGlobalTimer"))
        if t != T: T, last = t, m.vi
        if m.s16(sym("gCurrSaveFileNum")) == 4: sel = sel or m.vi
        if log and m.vi < j["first"] + 14: tr.append((m.vi, t & 0xFFFF, m.u32(sym("gNumVblanks")), "act", hex(m.u32(sym("gActiveSPTask"))), "aud", hex(m.u32(sym("sCurrentAudioSPTask"))), "gfx", hex(m.u32(sym("sCurrentDisplaySPTask"))), "rsp", [hex(m.rsp_reg(k)) for k in (32, 33)], "dbg", m.u8(0x8032D58C), "reset", m.u8(0x8032D584)))
    print(label, "write at", hit, "last game step", last, "select", sel, "end", m.vi, "alive", m.vi - last < 45, flush=True)
    for x in tr: print("   ", *x)
    if m.vi - last >= 45:
        print("    faulted", hex(m.u32(sym("__osFaultedThread"))), "active", hex(m.u32(sym("gActiveSPTask"))), "rsp", [hex(m.rsp_reg(k)) for k in (32, 33)], "vblanks", m.u32(sym("gNumVblanks")))
        for t in ("gMainThread", "gGameLoopThread", "gSoundThread"): print("    ", t, th(t))
go("as is", [], log=True); go("all back", range(8)); go("dbg+timer only kept", range(2, 8)); go("all but dbg kept", [1]); go("second line back", (2, 3, 4, 5)); go("third line back", (6, 7))
