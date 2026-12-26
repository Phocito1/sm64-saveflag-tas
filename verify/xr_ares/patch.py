"""Skeptic review of S-09: private copy of the S-03 test core (external/xr_src, external/n64headless_xr) with one more knob value. RESEARCH core, never used for a run.
a=1 exact audio length (as before); a=2 length with the lowest 3 bits zero, as include/PR/rcp.h:617 describes the register ("Bottom 3 bits are ignored"); a=3 both."""
import pathlib
R = pathlib.Path(__file__).resolve().parents[2]
p = R / "external/xr_src/ares/n64/ai/io.cpp"
t = p.read_bytes().decode()
o = "if(headless.aiSync) {"
assert t.count(o) == 1
t = t.replace(o, "if(headless.aiSync & 1) {")
o = "headless.log(5,"
assert t.count(o) == 1
t = t.replace(o, "if(headless.aiSync & 2) data = (u32)data & ~7u;\n    headless.log(5,")
p.write_bytes(t.encode())
c = R / "verify/xr_ares/CMakeLists.txt"
s = c.read_text().replace("external/rob_src", "external/xr_src").replace("n64headless_rob", "n64headless_xr").replace("/../ares_headless", "/../../scripts/ares_headless")
c.write_text(s)
b = R / "verify/xr_ares/build.sh"
b.write_bytes(b.read_text().replace("scripts/rob_ares", "verify/xr_ares").replace("n64headless_rob", "n64headless_xr").encode())
print(t[t.index("AI_LENGTH (mirrored)") - 40:][:700])
