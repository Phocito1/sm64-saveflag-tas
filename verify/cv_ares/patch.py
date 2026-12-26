"""Skeptic's own build: external/cv_src = external/ares-src (ares v148 + observation hooks only) plus MY sound unit, written from the numbers in
Accu64 docs/qualification/ai.md without copying external/cm_src. RESEARCH core.
Differences on purpose: absolute time instead of countdowns, the sound unit is brought up to date on every access, the CPU FREEZE on unmapped RCP
addresses and SI force-finish stay as in ares v148 (cm_src switches both off), no undefined RSP words.
Knobs: 1 phase in Count, 2 parity (1 = other countdown wrap), 3 opening beats later by n Count, 4 video clock offset in Hz (VI and AI together),
       5 extra clocks per cartridge DMA, 6 delay between countdown wrap edge and LEN step in Count (default 20)."""
import pathlib, shutil
R = pathlib.Path(__file__).resolve().parents[2]
D, S, B = R / "verify/cv_ares", R / "external/cv_src", R / "external/ares-src"
if not S.exists():
    shutil.copytree(B, S, ignore=shutil.ignore_patterns(".git"))


def sub(path, *pairs):
    t = (B / path).read_bytes().decode().replace("\r\n", "\n")
    for old, new in pairs:
        assert t.count(old) == 1, (path, old, t.count(old))
        t = t.replace(old, new)
    if (S / path).read_bytes().decode() != t:
        (S / path).write_bytes(t.encode())


sub("ares/n64/ai/ai.hpp", ("  struct DAC {\n", "  auto cvAdvance(s64 until) -> void;\n  auto cvEdge() -> u64;\n  auto cvBeat() -> void;\n  auto cvNow() -> u64;\n  auto cvDrop() -> void;\n\n  struct DAC {\n"))
sub("ares/n64/ai/ai.cpp", ("auto AI::main() -> void {\n  while(Thread::clock < 0) {\n    sample();\n    stream->frame(dac.left, dac.right);\n    step(dac.period);\n  }\n}\n", """//cv: t = absolute time of this thread in CPU clocks. A stereo frame is 1522 video clocks, the countdown wraps twice in it.
auto AI::cvNow() -> u64 { return headless.cv.t + (s64)cpu.clock - (s64)Thread::clock; }

auto AI::cvEdge() -> u64 {
  auto& c = headless.cv;
  u64 half = (io.dacRate + 2) & ~1u;                                           //video half clocks between two wraps
  u64 ticks = half * (2 * c.k + 1 + (headless.cvParity ? 1 : 0)) + 64 * (io.bitRate + 1);
  return c.origin + ticks * system.frequency() / (2ull * system.videoFrequency()) + 4 * headless.cvLag;
}

auto AI::cvDrop() -> void {
  while(io.dmaCount && !io.dmaLength[0]) {
    io.dmaCount--;
    if(!io.dmaCount) break;
    io.dmaAddress[0] = io.dmaAddress[1];
    io.dmaLength[0] = io.dmaLength[1];
    io.dmaOriginPc[0] = io.dmaOriginPc[1];
    mi.raise(MI::IRQ::AI);
  }
}

auto AI::cvBeat() -> void {
  auto& c = headless.cv;
  if(!io.dmaEnable || !io.dmaCount || c.frames > 2) return;
  c.frames += 2;
  io.dmaLength[0] -= 8;
  cvDrop();
}

auto AI::cvAdvance(s64 until) -> void {
  auto& c = headless.cv;
  while(Thread::clock < until) {
    u64 stop = c.t + (until - Thread::clock);
    u64 edge = c.on ? cvEdge() : ~0ull;
    u64 next = min(stop, min(edge, c.open ? c.open : ~0ull));
    if(next > c.t) { step(next - c.t); c.t = next; }
    if(c.open && c.t >= c.open) {
      bool first = !c.second;
      cvBeat();
      c.open = first ? c.open + 14 * 4 : 0;
      c.second = first;
    } else if(c.t >= edge) {
      c.k++;
      if(c.frames) c.frames--;
      if(!c.open) cvBeat();
    } else if(next == stop) break;
  }
}

auto AI::main() -> void {
  cvAdvance(0);
}
"""))
sub("ares/n64/ai/io.cpp",
    ("  n32 data;\n", "  cvAdvance(cpu.clock);\n  n32 data;\n"),
    ("    data.bit(0,17) = io.dmaLength[0];\n", "    data.bit(0,17) = io.dmaCount ? (u32)io.dmaLength[0] : 0;\n"),
    ("  n32 data = data_;\n", "  n32 data = data_;\n  cvAdvance(cpu.clock);\n"),
    ("      if(io.dmaCount == 0) mi.raise(MI::IRQ::AI);\n", "      bool idle = io.dmaCount == 0;\n      if(idle) mi.raise(MI::IRQ::AI);\n"),
    ("      io.dmaCount++;\n", "      io.dmaCount++;\n      headless.cvLog(1, cvNow(), length, idle);\n      cvDrop();\n      if(idle && io.dmaCount && !headless.cv.open) headless.cv.open = cvNow() + 4 * (20 + headless.cvOpen), headless.cv.second = 0;\n"),
    ("    io.dacRate = data.bit(0,13);\n", "    io.dacRate = data.bit(0,13);\n    headless.cvLog(2, cvNow(), io.dacRate, 0);\n"),
    ("    dac.precision = io.bitRate + 1;\n", "    dac.precision = io.bitRate + 1;\n    headless.cvLog(3, cvNow(), io.bitRate, 0);\n    if(!headless.cv.on) headless.cv.on = 1, headless.cv.origin = cvNow() + 4 * (3 + headless.cvPhase);\n"))
sub("ares/n64/system/system.hpp", ("return information.videoFrequency; }", "return information.videoFrequency + headless.cvHz; }"))
sub("ares/n64/memory/bus.hpp", ("inline auto Bus::freezeUnmapped(u32 address) -> void {\n", "inline auto Bus::freezeUnmapped(u32 address) -> void {\n  headless.cvLog(9, 0, address, (u32)cpu.ipu.pc);\n"))
sub("ares/n64/vi/io.cpp", ("    io.quarterLineDuration = data.bit( 0,11);\n", "    io.quarterLineDuration = data.bit( 0,11);\n    headless.cvLog(4, headless.cv.t + (s64)cpu.clock - (s64)ai.clock, data, 0);\n"))
sub("ares/n64/pi/io.cpp", ("    cpu.queueInsert(Queue::PI_DMA_Write, dmaDuration(false));\n", "    cpu.queueInsert(Queue::PI_DMA_Write, dmaDuration(false) + headless.cvPi);\n"))

h = (R / "scripts/ares_headless/hooks.hpp").read_text()
o = "  bool dmaLog = false;\n"
assert h.count(o) == 1
(D / "hooks.hpp").write_text(h.replace(o, """  // cv: sound unit state and event log {kind, time low, time high, a, b}
  struct Cv { u64 t = 0, origin = 0, k = 0, open = 0; u32 on = 0, frames = 0, second = 0; } cv;
  s64 cvPhase = 0, cvParity = 0, cvOpen = 0, cvHz = 0, cvPi = 0, cvLag = 20;
  struct Ev { u32 kind, lo, hi, a, b; };
  std::vector<Ev> cvEv;
  auto cvLog(u32 k, u64 t, u32 a, u32 b) -> void { if(cvEv.size() < 200000) cvEv.push_back({k, (u32)t, (u32)(t >> 32), a, b}); }
""" + o))
(D / "api.inc").write_text("""
API void n64_rob_knob(int k, long long v) {
  auto& h = N::headless;
  if(k == 1) h.cvPhase = v;
  if(k == 2) h.cvParity = v;
  if(k == 3) h.cvOpen = v;
  if(k == 4) h.cvHz = v;
  if(k == 5) h.cvPi = v;
  if(k == 6) h.cvLag = v;
}
API u32 n64_cv_events(u32* out) {
  auto& e = N::headless.cvEv;
  if(out) memcpy(out, e.data(), e.size() * sizeof(e[0]));
  return e.size();
}
""")
X = R / "verify/cm_ares"
(D / "CMakeLists.txt").write_text((X / "CMakeLists.txt").read_text().replace("external/cm_src", "external/cv_src").replace("n64headless_cm", "n64headless_cv"))
(D / "build.sh").write_bytes((X / "build.sh").read_text().replace("verify/cm_ares", "verify/cv_ares").replace("n64headless_cm", "n64headless_cv").replace("-j 10", "-j 6").encode())
print("ok")
