"""S-14: patches the private ares copy external/co_src (a copy of external/xr_src) with console-variation knobs and a trace of unusual RSP behaviour.
RESEARCH core. All knobs at rest (0) = same behaviour as external/n64headless_xr. Run once: external/venv/Scripts/python.exe scripts/co_ares/patch.py"""
import pathlib
R = pathlib.Path(__file__).resolve().parents[2]
A = R / "external/co_src/ares/n64"
RSP_TRACE = """
//S-14 trace. kinds: 1 odd jump target, 2 reserved scalar op, 3 reserved vector op, 4 DMEM access in the range of a DMA read in flight, 5 DMEM address above 0xfff (wraps),
//6 DMA length written while one is pending, 7 DP register write, 8 SP status/semaphore write, 9 DMA row at or above 4 MB, 10 branch in a delay slot, 11 IMEM load,
//12 BREAK, 14 DMA with rows and gap, 17 read of a DP register, 18 DMEM store in the range of a DMA write in flight, 19 DMA longer than DMEM end (wraps)
auto RSP::coOp(u32 op) -> void {
  u32 t = op >> 26, f = op & 63, rs = op >> 21 & 31, rt = op >> 16 & 31, rd = op >> 11 & 31;
  auto odd = [&](u32 k, u32 a, u32 b) { headless.odd(k, ipu.pc, a, b); };
  bool br = (t >= 2 && t <= 7) || (t == 1) || (t == 0 && (f == 8 || f == 9));
  if(br && branch.inDelaySlot()) odd(10, op, branch.nextpc);
  if(t == 0) {
    if((f == 8 || f == 9) && (ipu.r[rs].u32 & 3)) odd(1, ipu.r[rs].u32, op);
    if(f == 13) odd(12, op, 0);
    static const u64 ok = 0x0c0f'2000'0000'0000ull;
    bool good = f == 0 || f == 2 || f == 3 || f == 4 || f == 6 || f == 7 || f == 8 || f == 9 || f == 13 || (f >= 0x20 && f <= 0x27) || f == 0x2a || f == 0x2b;
    if(!good) odd(2, op, 0);
  } else if(t == 1) { if(rt != 0 && rt != 1 && rt != 16 && rt != 17) odd(2, op, 0); }
  else if(t == 16) {
    if(rs == 4) {
      u32 v = ipu.r[rt].u32;
      if(rd >= 8) odd(7, rd & 15, v);
      else if(rd == 4 || rd == 7) odd(8, rd, v);
      else if(rd == 2 || rd == 3) { if(dma.full.any()) odd(6, rd, v); if((v >> 12 & 255) && v >> 20) odd(14, v, dma.pending.dramAddress); }
    } else if(rs == 0) { if(rd >= 8) odd(17, rd & 15, 0); }
    else odd(2, op, 0);
  } else if(t == 18) {
    if(op >> 25 & 1) { u32 x = f; if(x == 0x12 || (x >= 0x16 && x <= 0x1c) || x == 0x1e || x == 0x1f || x == 0x2e || x == 0x2f || (x >= 0x38 && x <= 0x3e)) odd(3, op, 0); }
    else if(rs != 0 && rs != 2 && rs != 4 && rs != 6) odd(2, op, 0);
  } else if(t == 50 || t == 58) { if((op >> 11 & 31) > 11 || (t == 50 && (op >> 11 & 31) == 10)) odd(2, op, 0); }
  else if(!(t >= 2 && t <= 15) && t != 32 && t != 33 && t != 35 && t != 36 && t != 37 && t != 39 && t != 40 && t != 41 && t != 43) odd(2, op, 0);
}
auto RSP::coMem(u32 address, bool write) -> void {
  if(headless.inDma || status.halted) return;
  if(address & ~0xfffu) headless.odd(5, ipu.pc, address, write);
  u32 a = address & 0xfff;
  auto in = [&](auto& d) { return !d.pbusRegion && ((a - (u32)d.pbusAddress) & 0xfff) < (d.count ? 0x1000u : (u32)d.length + 8); };
  if(dma.busy.any() && in(dma.current)) { if(dma.busy.read) headless.odd(4, ipu.pc, a, (u32)dma.current.pbusAddress << 16 | write); else if(write) headless.odd(18, ipu.pc, a, (u32)dma.current.pbusAddress << 16); }
  if(dma.full.any() && in(dma.pending)) { if(dma.full.read) headless.odd(4, ipu.pc, a, (u32)dma.pending.pbusAddress << 16 | write); else if(write) headless.odd(18, ipu.pc, a, (u32)dma.pending.pbusAddress << 16); }
}
"""
E = [
 ("ai/ai.cpp", "    step(dac.period);\n", "    if(headless.aiExact) { u64 t = (u64)(io.dacRate + 1) * system.frequency() + headless.aiFrac; step(t / headless.vclk()); headless.aiFrac = t % headless.vclk(); }\n    else step(dac.period);\n"),
 ("vi/vi.cpp", "  Thread::clock += scaled / system.videoFrequency();\n  clockFraction = scaled % system.videoFrequency();", "  Thread::clock += scaled / headless.vclk();\n  clockFraction = scaled % headless.vclk();"),
 ("ai/io.cpp", "    headless.log(5,", "    headless.aiReads++; if(headless.aiReads == headless.oneShot) data = (u32)data + headless.oneShotAdd;\n    headless.log(5,"),
 ("rsp/dma.cpp", "dma.clock = (Thread::clock - thread.clock) - clocks - headless.spExtra;", "dma.clock = (Thread::clock - thread.clock) - clocks - headless.spExtra - (s64)(clocks / 3 * headless.spPer8 >> 8) - headless.rnd(headless.spJit);\n  if(headless.trace && dma.current.dramAddress + dma.current.length >= 0x400000) headless.odd(9, ipu.pc, dma.current.dramAddress, (u32)dma.busy.write);"),
 ("rsp/dma.cpp", "auto RSP::dmaTransferStep() -> void {\n", "auto RSP::dmaTransferStep() -> void {\n  headless.inDma = true;\n  if(headless.trace && dma.current.pbusRegion && dma.busy.read) headless.odd(11, ipu.pc, dma.current.dramAddress, (u32)dma.current.pbusAddress << 16 | (u32)dma.current.length);\n  if(headless.trace && (u32)dma.current.pbusAddress + dma.current.length >= 0x1000) headless.odd(19, ipu.pc, dma.current.dramAddress, (u32)dma.current.pbusAddress << 16 | (u32)dma.current.length);\n"),
 ("rsp/dma.cpp", "  if(dma.current.count) {\n", "  headless.inDma = false;\n  if(dma.current.count) {\n"),
 ("rsp/rsp.cpp", "  if(headless.onRsp) headless.onRsp(ipu.pc, instruction);\n", "  if(headless.onRsp) headless.onRsp(ipu.pc, instruction);\n  if(headless.trace) coOp(instruction);\n"),
 ("rsp/rsp.cpp", "auto RSP::instructionBranchEpilogue() -> s32 {", RSP_TRACE + "\nauto RSP::instructionBranchEpilogue() -> s32 {"),
 ("rsp/rsp.hpp", "  auto instruction() -> void;\n  auto instructionPrologue", "  auto coOp(u32 op) -> void;\n  auto coMem(u32 address, bool write) -> void;\n  auto instruction() -> void;\n  auto instructionPrologue"),
 ("rsp/rsp.hpp", "      if (system.homebrewMode) self.debugger.dmemReadWord(address, Size, \"RSP\");\n", "      if (system.homebrewMode) self.debugger.dmemReadWord(address, Size, \"RSP\");\n      if(headless.trace && Size == Byte) self.coMem(address, false);\n"),
 ("rsp/rsp.hpp", "      if (system.homebrewMode) self.debugger.dmemWriteWord(address, Size, value);\n", "      if (system.homebrewMode) self.debugger.dmemWriteWord(address, Size, value);\n      if(headless.trace && Size == Byte) self.coMem(address, true);\n"),
 ("pi/io.cpp", "dmaDuration(false) + headless.piExtra", "dmaDuration(false) + headless.piExtra + headless.rnd(headless.piJit)"),
 ("rdp/render.cpp", "  if(!command.crashed) {\n    mi.raise(MI::IRQ::DP);", "  headless.log(6, headless.total, headless.rspTasks, 0, 0);\n  if(!command.crashed && headless.rdpDelay) {\n    cpu.queueInsert(Queue::CO_DP, headless.rdpDelay + headless.rnd(headless.rdpJit));\n  } else if(!command.crashed) {\n    mi.raise(MI::IRQ::DP);"),
 ("cpu/cpu.cpp", "    case Queue::GDB_Poll:      return cpu.gdbPoll();", "    case Queue::GDB_Poll:      return cpu.gdbPoll();\n    case Queue::CO_DP: if(!rdp.command.crashed) { mi.raise(MI::IRQ::DP); rdp.command.bufferBusy = 0; rdp.command.pipeBusy = 0; } return;"),
 ("n64.hpp", "      GDB_Poll,\n", "      GDB_Poll,\n      CO_DP,\n"),
 ("n64.hpp", "  #include <n64/pi/bus.hpp>\n", "  #include <n64/pi/bus.hpp>\n  inline auto Headless::vclk() -> u64 { return system.videoFrequency() + vclkAdd; }\n"),
 ("cpu/cpu.hpp", "      auto fill(u32 paddr, CPU& cpu) -> void {\n        cpu.step(48 * 2);", "      auto fill(u32 paddr, CPU& cpu) -> void {\n        cpu.step(48 * 2 + headless.missExtra + headless.rnd(headless.missJit));"),
 ("cpu/dcache.cpp", "auto CPU::DataCache::Line::fill(u32 paddr) -> void {\n  cpu.step(40 * 2);", "auto CPU::DataCache::Line::fill(u32 paddr) -> void {\n  cpu.step(40 * 2 + headless.missExtra + headless.rnd(headless.missJit));"),
]
for n, o, w in E:
    p = A / n
    raw = p.read_bytes().decode()
    crlf = "\r\n" in raw
    t = raw.replace("\r\n", "\n")
    if w in t:
        print("already", n); continue
    assert t.count(o) == 1, (n, o, t.count(o))
    t = t.replace(o, w)
    p.write_bytes((t.replace("\n", "\r\n") if crlf else t).encode())
    print("patched", n)
h = R / "scripts/co_ares/hooks.hpp"
t = h.read_text()
if "aiExact" not in t:
    t = t.replace("  auto log(u32 kind", """  // co_ (S-14): console variations, all at rest = 0
  s64 aiExact = 0;             // 1 = sample clock is exactly the video clock / (DACRATE+1), as documented; 0 = ares (period cut to whole CPU clocks)
  u64 aiFrac = 0;
  s64 spPer8 = 0;              // extra SP DMA time per 8 bytes, in 1/256 clock
  s64 rdpDelay = 0, rdpJit = 0;// clocks between the last RDP command and the DP interrupt, and a random part
  s64 piJit = 0, spJit = 0, missJit = 0, missExtra = 0;
  s64 vclkAdd = 0;             // Hz added to the video clock
  u64 aiReads = 0; u64 oneShot = 0; s64 oneShotAdd = 0;
  u64 seed = 0x9e3779b97f4a7c15ull;
  auto rnd(s64 n) -> s64 { if(n <= 0) return 0; seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return (s64)((seed >> 11) % (u64)(n + 1)); }
  auto vclk() -> u64;
  bool trace = false, inDma = false;
  struct Odd { u32 task, kind, pc, a, b, n; };
  std::vector<Odd> odds;
  auto odd(u32 kind, u32 pc, u32 a, u32 b) -> void {
    if(!trace) return;
    for(size_t i = odds.size(), k = 0; i-- > 0 && k < 400; k++) { auto& o = odds[i]; if(o.task != rspTasks) break; if(o.kind == kind && o.pc == pc) { o.n++; return; } }
    if(odds.size() < 200000) odds.push_back({rspTasks, kind, pc, a, b, 1});
  }
  auto log(u32 kind""", 1)
    # rspTasks must be declared before odd(): move it up
    t = t.replace("  u32 rspTasks = 0;\n", "", 1).replace("  // co_ (S-14)", "  u32 rspTasks = 0;\n  // co_ (S-14)", 1)
    h.write_text(t)
a = R / "scripts/co_ares/api.inc"
t = a.read_text()
if "aiExact" not in t:
    t = t.replace("  if(k == 3) N::headless.aiSync = v;\n", "  if(k == 3) N::headless.aiSync = v;\n" + "".join(f"  if(k == {k}) {s}\n" for k, s in [
        (4, "N::headless.aiExact = v;"), (5, "N::headless.spPer8 = v;"), (6, "N::vi.clock += v;"), (7, "N::headless.rdpDelay = v;"), (8, "N::headless.seed = 0x9e3779b97f4a7c15ull * (u64)(2 * v + 1);"),
        (9, "N::headless.piJit = v;"), (10, "N::headless.spJit = v;"), (11, "N::headless.missExtra = v;"), (12, "N::headless.missJit = v;"), (13, "N::headless.vclkAdd = v;"),
        (14, "N::headless.oneShot = v;"), (15, "N::headless.oneShotAdd = v;"), (16, "N::headless.trace = v; if(v) N::headless.odds.clear();"), (17, "N::ai.clock += v;"), (18, "N::headless.rdpJit = v;")]))
    t += """
API u32 n64_co_count() { return N::headless.odds.size(); }
API void n64_co_get(u32* out) { memcpy(out, N::headless.odds.data(), N::headless.odds.size() * sizeof(N::Headless::Odd)); }
"""
    a.write_text(t)
print("done")
