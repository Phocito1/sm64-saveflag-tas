"""Makes external/ax_src: external/accu_src plus a sound clock that follows the console measurements in Accu64 (docs/ai.md, src/ai/ai.c). RESEARCH core.
AI knob (k=3) is a sum of:
  1  AI_LENGTH brought up to date on a read (fixes rr)
  2  length rounded DOWN to 8 (our old "ii8")
  4  length rounded UP to 8: the last 8-byte beat stays visible until it is finished (Accu64 tests 400-411)
  8  console sample period: divider (DACRATE + 2) & ~1 and no rounding to a whole Hz or clock (tests 412-417, 1574: 1465.25 to 1465.75 Count per frame at 1520)
 16  two beats are taken at once when playback starts from idle (docs/ai.md: up to two beats of early progress)
0 leaves every value as in ares v148."""
import pathlib, shutil
R = pathlib.Path(__file__).resolve().parents[2]
S = R / "external/ax_src"
if not S.exists():
    shutil.copytree(R / "external/accu_src", S)


def sub(path, old, new):
    p = S / path
    t = p.read_bytes().decode()
    if new in t:
        return
    assert t.count(old) == 1, (path, old, t.count(old))
    p.write_bytes(t.replace(old, new).encode())


sub("ares/n64/ai/io.cpp", "if(headless.aiSync & 2) data = (u32)data & ~7u;",
    "if(headless.aiSync & 2) data = (u32)data & ~7u;\n    if(headless.aiSync & 4) data = ((u32)data + 7) & ~7u;")
sub("ares/n64/ai/io.cpp", "      if(io.dmaCount == 0) mi.raise(MI::IRQ::AI);\n",
    "      if(io.dmaCount == 0) mi.raise(MI::IRQ::AI);\n      bool idle = io.dmaCount == 0;\n")
sub("ares/n64/ai/io.cpp", "      io.dmaCount++;\n",
    "      io.dmaCount++;\n      if((headless.aiSync & 16) && idle && io.dmaEnable) for(u32 n : range(4)) { (void)n; if(io.dmaCount && io.dmaLength[0] > 4) sample(); }\n")
sub("ares/n64/ai/ai.cpp", "    step(dac.period);\n", """    if(headless.aiSync & 8) {
      // CPU clocks per frame = system clock * divider / video clock, remainder carried over
      u64 num = (u64)system.frequency() * (((u32)io.dacRate + 2) & ~1u) + headless.aiCarry, den = system.videoFrequency();
      headless.aiCarry = num % den;
      step(num / den);
    } else step(dac.period);
""")
D, X = R / "verify/ax_ares", R / "verify/accu_ares"
h = (X / "hooks.hpp").read_text()
o = "  bool dmaLog = false;"
assert h.count(o) == 1
(D / "hooks.hpp").write_text(h.replace(o, "  u64 aiCarry = 0;  // sound clock remainder\n" + o))
(D / "api.inc").write_text((X / "api.inc").read_text())
(D / "CMakeLists.txt").write_text((X / "CMakeLists.txt").read_text().replace("external/accu_src", "external/ax_src").replace("n64headless_accu", "n64headless_ax"))
(D / "build.sh").write_bytes((X / "build.sh").read_text().replace("verify/accu_ares", "verify/ax_ares").replace("n64headless_accu", "n64headless_ax").encode())
print("ok")
