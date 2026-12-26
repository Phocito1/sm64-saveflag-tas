"""S-13: tools for forced writes (RESEARCH ONLY, L2). Run v3 from a state after the derail, leave VCUtM by its own exit, judge where the game ends up.
kind(): ENDING = the level script runs inside levels/ending (segment 0x0E holds that script and sCurrentCmd points into it), SELECT = file number 4 (stage select), else the list of levels."""
import collections, json, pickle, struct, sys, time, random
from bs_lib import *
O = ROOT / "runs/de"
ROM = (ROOT / "roms/baserom.us.z64").read_bytes()
END = ROM[0x4AC4B0:0x4AC4B0 + 0x78]                    # level_ending_entry, ROM address from sm64.us.map
SEG, CMD, FILE = 0x8033B400, 0x8038BE28, sym("gCurrSaveFileNum")   # sSegmentTable; sCurrentCmd from the disassembly of level_script_execute
def ending(m):
    b = 0x80000000 | m.u32(SEG + 4 * 14) & 0x7FFFFF; c = m.u32(CMD)
    return b <= c < b + 0xC0 and m.read(b, 0x40) == END[:0x40]
def plain(first, src="runs/bs/v3_5040.pkl"):
    n64.DLL = ROOT / "external/n64headless/libn64.dll"
    s, e = pickle.load(open(ROOT / src, "rb")); m = N64(); m.load(s); m.movie(e + [0] * 3000)
    while m.vi < first: m.frame()
    return m, m.save(), e
def watch(m, last, step=3):
    lv, end, sel = [], None, None
    tl, since = m.u32(T), m.vi
    while m.vi < last:
        m.frame(step); q = (m.s16(LV), m.s16(AR)); t = m.u32(T)
        if t != tl: tl, since = t, m.vi
        if not lv or lv[-1] != q: lv.append(q)
        if ending(m): end = end or m.vi
        if m.s16(FILE) == 4: sel = sel or m.vi
        if m.vi - since > 45: break
    return dict(end=end, sel=sel, lv=lv, alive=m.vi - since <= 45, vi=m.vi, act=hex(m.u32(G + 12)))
def kind(r): return ("ENDING" if r["end"] else "SELECT" if r["sel"] else "L" + "-".join(str(a) for a, _ in r["lv"])) + ("" if r["alive"] else " stops")
