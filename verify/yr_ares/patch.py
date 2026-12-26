"""Skeptic review of S-12: private copy of the research core with other readings of "bottom 3 bits are ignored". RESEARCH core, never used for a run.
Extra knob values for a (added to the old bits): 4 = round UP to a multiple of 8 (the 8-byte word is counted off after both samples have played); 8 = round down and one word more fetched ahead (never below 0);
16 = round down, but at the last sample of a buffer the next buffer's length is shown instead of 0 (a counter that really steps by 8 moves on to the next buffer at once)."""
import pathlib
R = pathlib.Path(__file__).resolve().parents[2]
p = R / "external/yr_src/ares/n64/ai/io.cpp"
t = p.read_bytes().decode(); o = "if(headless.aiSync & 2) data = (u32)data & ~7u;"
assert t.count(o) == 1
t = t.replace(o, o + "\n    if(headless.aiSync & 4) data = ((u32)data + 7) & ~7u;\n    if(headless.aiSync & 8) { u32 v = (u32)data & ~7u; data = v >= 8 ? v - 8 : 0; }\n    if(headless.aiSync & 16) { u32 v = (u32)data & ~7u; if(!v && io.dmaCount > 1) v = (u32)io.dmaLength[1] & ~7u; data = v; }")
p.write_bytes(t.encode())
for n in ("CMakeLists.txt", "build.sh"):
    f = R / "verify/yr_ares" / n; f.write_bytes(f.read_bytes().decode().replace("\r\n", "\n").replace("xr_src", "yr_src").replace("n64headless_xr", "n64headless_yr").replace("verify/xr_ares", "verify/yr_ares").encode())
print(t[t.index("AI_LENGTH (mirrored)"):][:1000])
