"""S-13, RESEARCH ONLY (forced write, L2): the fast exit of S-07 (Castle Grounds at VI 5038 without a write) together with a target that leads to the ending.
    python scripts/de_s07.py <list.json> <rr|ii8> <vi of the write>
Forced: nothing / debug byte alone / debug byte with the text byte set too / eval_script_op returns 1 / a real 32-byte block over eval_script_op / a real block over the level script.
When the stage select opens, it is worked as in stagesel_direct_1: stick/C presses down to 25, then A."""
import ctypes
from de_lib import *
import de_sweep as D
lst, mode, at = sys.argv[1], sys.argv[2], int(sys.argv[3])
n64.DLL = ROOT / ("external/n64headless_xr/libn64.dll" if mode == "ii8" else "external/n64headless_vk/libn64.dll"); m = n64.N64(recompiler=mode == "rr")
def reset():
    if mode == "ii8": m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset()
reset(); j = json.load(open(lst)); e = [int(v, 16) if isinstance(v, str) else v for v in (j["input"] if isinstance(j, dict) else j)]
m.movie(e + [0] * 4000)
while m.vi < at: m.frame()
S = m.save(); B = 0xA0000000
ev = json.load(open(O / "eval.32.json")); sc = json.load(open(O / "scr.32.json")); random.Random(9).shuffle(ev); random.Random(9).shuffle(sc)
T1 = [("nothing", []), ("debug byte alone", [(0x32D58C, b"\xAB\0\0\0")]), ("debug + text byte", [(0x32D58C, b"\xAB\0\0\0"), (0x32D598, b"\x12\0\0\0")]), ("eval returns 1", [(0x37E2B0, bytes.fromhex("24020001"))])]
T1 += [(f"real block on eval_script_op {a:x}", [(a, bytes.fromhex(d))]) for a, d in [x for x in ev if x[0] in (0x37E1C0, 0x37E298)][:8]]
T1 += [(f"real block on level script {a:x}", [(a, bytes.fromhex(d))]) for a, d in sc[:8]]
print(lst, mode, "list length", len(e), "write at VI", m.vi, "poll", m.polls, flush=True)
for name, w in T1:
    m.load(S); reset(); m.movie(e + [0] * 4000)
    for a, d in w:
        for i in range(0, len(d), 4): m.w32(B | a + i, int.from_bytes(d[i:i + 4], "big"))
    seen, sel, end, nof = [], None, None, 0; last, since = m.u32(T), m.vi; why = ""
    while m.vi < at + 700:
        m.frame(); t = m.u32(T)
        if t != last: last, since = t, m.vi
        x = D.where(m); nof += m.s16(LV) == 18 and not m.u32(G + 0x68)
        if x != "main" and (not seen or seen[-1][1] != x): seen.append((m.vi, x))
        if x == "ending" and not end: end = m.vi
        if x == "select" and not sel: sel = m.vi
        if m.u32(D.FAULT): why = "crash"; break
        if m.vi - since > 90: why = "stops"; break
    print(f"  {name:42} ending {end} select {sel} VI without floor {nof} {why} at {m.vi} level {m.s16(LV)} path {seen[:7]}", flush=True)
