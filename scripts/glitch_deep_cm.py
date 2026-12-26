"""Research view of the first derailed audio task: every command dispatch, sound-chip memory at the key moments, origin of the write address.
Input only from power-on; the RSP runs in the interpreter with a read-only hook from poll 2296.   python scripts/glitch_deep.py <movie.json> <out.pkl>"""
import json, pathlib, pickle, sys
import n64
n64.DLL = n64.ROOT / "external/n64headless_cm/libn64.dll"
S = n64.sym
e = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]
m = n64.N64(recompiler=False)
import ctypes as _C
for _k, _v in ((3, 32), (4, 0), (5, 5)):
    m.d.n64_rob_knob(_C.c_int(_k), _C.c_longlong(_v))
m.movie(e)
while m.polls < 2296:
    m.frame()
W = int(sys.argv[3])  # frame of the write
while m.vi < W - 1:
    m.frame()
seg = {i: m.u32(S("sSegmentTable") + 4 * i) for i in range(32)}
pool = {k: hex(m.u32(S(k))) for k in ("sPoolStart", "sPoolEnd", "sPoolListHeadL", "sPoolListHeadR")}
ram0 = m.rdram()
st = dict(n=0, cmds=[], mems=[], wr=None, pend=None, big=False, trail=[])
def regs():
    return [m.rsp_reg(i) for i in range(32)]
def hook(pc, op):
    st["n"] += 1
    if st["pend"]:
        st["mems"].append((st["pend"], st["n"], m.rsp_mem()[0])); st["pend"] = None
    if pc == 0x10C:
        r = regs(); st["cmds"].append((st["n"], r[26], r[25], r[2], r[28], r[27], r[30], r[29], m.d.n64_rsp_tasks()))
        w, t = r[26], r[2] & 0xFFF
        if (w >> 24 == 2 and r[25] & 0xFFFF > 0x1000) or (r[2] == 0 and not any(x[0] == "first zero" for x in st["mems"])):
            st["mems"].append(("wipe command" if w >> 24 == 2 else "first zero", st["n"], m.rsp_mem()[0]))
        if st["big"] and st["wr"] is None and len(st["mems"]) < 12:
            st["mems"].append(("after long read", st["n"], m.rsp_mem()[0])); st["regs"] = r
    if op >> 26 == 0x10 and op >> 21 & 31 == 4:
        rd, v = op >> 11 & 31, m.rsp_reg(op >> 16 & 31)
        if rd == 2 and v >> 12 & 0xFF:
            st["big"] = True
        if rd == 3 and st["big"] and st["wr"] is None:
            st["wr"] = (st["n"], regs()); st["mems"].append(("at the write", st["n"], m.rsp_mem()[0]))
    if st["big"] and st["wr"] is None:
        st["trail"].append((st["n"], pc, op))
        if len(st["trail"]) > 90000: del st["trail"][:20000]
m.on_rsp(hook)
while m.vi < W:
    m.frame()
m.on_rsp(None)
pickle.dump(dict(st=st, seg=seg, pool=pool, ram0=ram0, flags=m.u32(0x80207708), ram1=m.rdram()), open(sys.argv[2], "wb"))
print("vi", m.vi, "flags", f"{m.u32(0x80207708):08x}", "cmds", len(st["cmds"]), "mems", [(a, b) for a, b, _ in st["mems"]])
print("pool", pool); print("seg", {k: hex(v) for k, v in seg.items() if v})
