"""Makes external/cm_src: external/ax_src plus a sound unit built from the console measurements in Accu64
(docs/qualification/ai.md) and the undefined RSP words Accu64 measured. RESEARCH core. See research/S-16-console-model.md.
Knob 3 (sum): 1, 2, 4, 8, 16 as in verify/ax_ares/patch.py. 32 = the new model, use it alone.
Knob 4: extra phase of the sample clock in Count (0 = the measured phase), only used at the first DACRATE/BITRATE programming.
Knob 5 (sum): 1 = COP1/COP0 words that write SP_MEM_ADDR and stores 2A, 2C-2F, only as measured
              2 = the same words with every rd (GUESS: they act as MTC0)
              4 = BREAK right after a status write uses the old interrupt enable (measured)
Knob 6: 1 = log undefined RSP words that are executed (n64_cm_words).
Knob 7: 1 = DPC_STATUS shows an idle RDP after a finished list. Only so that Accu64's 1402 scopes agree to start; never for a game."""
import pathlib, shutil
R = pathlib.Path(__file__).resolve().parents[2]
S = R / "external/cm_src"
if not S.exists():
    shutil.copytree(R / "external/ax_src", S)


def sub(path, old, new, n=1):
    src = (R / "external/ax_src" / path)
    p = S / path
    key = str(path)
    if key not in done:
        done[key] = src.read_bytes().decode()  # always start from the unpatched file, so the patch can be edited and rerun
    t = done[key]
    assert t.count(old) == n, (path, old, t.count(old))
    done[key] = t.replace(old, new)


done = {}
AI = "ares/n64/ai/"
sub(AI + "ai.hpp", "  struct DAC {\n", """  //cm: beat-level model, all times in CPU clocks (4 per Count)
  struct CM {
    s64 toWrap;   // clocks to the next countdown wrap (two wraps per stereo frame)
    s64 toEdge;   // clocks to the next frame edge, -1 = none pending
    s64 toFetch;  // clocks to an opening fetch, -1 = none pending
    u64 carry;
    u32 running, parity, held, get;
    u32 ring[8];
  } cm;
  auto cmMain() -> void;
  auto cmFetch() -> void;
  auto cmRetire() -> void;
  auto cmEdge() -> void;
  auto cmClocks(u64 ticks) -> s64;
  auto cmStart() -> void;

  struct DAC {
""")
sub(AI + "ai.cpp", "auto AI::main() -> void {\n", """//cm: one divider tick is half a video clock. Remainders carry over, so no drift.
auto AI::cmClocks(u64 ticks) -> s64 {
  u64 num = (u64)system.frequency() * ticks + cm.carry, den = 2ull * system.videoFrequency();
  cm.carry = num % den;
  return num / den;
}

//the countdown starts when DACRATE and BITRATE have both been written (Accu64 AWO1) and then runs for ever (ART1, AFD1)
auto AI::cmStart() -> void {
  if(cm.running || !io.dacRate || !io.bitRate) return;
  cm.running = 1;
  cm.parity = 0;
  cm.carry = 0;
  s64 now = (s64)cpu.clock - Thread::clock;
  cm.toWrap = now + 3 * 4 + headless.aiPhase * 4 + cmClocks((io.dacRate + 2) & ~1u);
}

//descriptors without bytes left leave the queue, the next one raises MI.AI
auto AI::cmRetire() -> void {
  while(io.dmaCount && io.dmaLength[0] == 0) {
    if(--io.dmaCount) {
      io.dmaAddress[0]  = io.dmaAddress[1];
      io.dmaLength[0]   = io.dmaLength[1];
      io.dmaOriginPc[0] = io.dmaOriginPc[1];
      mi.raise(MI::IRQ::AI);
    }
  }
}

//one 8-byte beat (two stereo frames) goes into the two-beat buffer; AI_LENGTH counts bytes not fetched yet
auto AI::cmFetch() -> void {
  if(!io.dmaCount || !io.dmaLength[0] || !io.dmaEnable || cm.held > 2) return;
  for(u32 n : range(2)) {
    (void)n;
    io.dmaAddress[0].bit(13,23) += io.dmaAddressCarry;
    cm.ring[(cm.get + cm.held++) & 7] = rdram.ram.read<Word>(io.dmaAddress[0], RBusDevice::AI_DMA);
    io.dmaAddress[0].bit(0,12) += 4;
    io.dmaAddressCarry = io.dmaAddress[0].bit(0,12) == 0;
  }
  io.dmaLength[0] -= 8;
  cmRetire();
}

auto AI::cmEdge() -> void {
  if(cm.held) {
    u32 data = cm.ring[cm.get++ & 7];
    cm.held--;
    dac.left  = (s16)(data >> 16) / 32768.0;
    dac.right = (s16)(data >>  0) / 32768.0;
  } else {
    dac.left  *= dac.decayFactor;
    dac.right *= dac.decayFactor;
    if(fabs(dac.left)  < 1e-7) dac.left  = 0.0;
    if(fabs(dac.right) < 1e-7) dac.right = 0.0;
  }
  stream->frame(dac.left, dac.right);
  if(cm.toFetch < 0) cmFetch();
}

auto AI::cmMain() -> void {
  while(Thread::clock < 0) {
    if(!cm.running) {  //silence before the first programming
      cm.carry -= Thread::clock;
      step(-Thread::clock);
      while(cm.carry >= dac.period) { cm.carry -= dac.period; stream->frame(0.0, 0.0); }
      continue;
    }
    s64 n = min(-Thread::clock, cm.toWrap);
    if(cm.toEdge >= 0) n = min(n, cm.toEdge);
    if(cm.toFetch >= 0) n = min(n, cm.toFetch);
    step(n);
    cm.toWrap -= n;
    if(cm.toEdge >= 0) cm.toEdge -= n;
    if(cm.toFetch >= 0) cm.toFetch -= n;
    if(cm.toFetch == 0) {
      cm.toFetch = -1;
      cmFetch();
      if(io.dmaCount && io.dmaEnable && cm.held <= 2) cm.toFetch = 14 * 4;
    }
    if(cm.toEdge == 0) { cm.toEdge = -1; cmEdge(); }
    if(cm.toWrap == 0) {
      u32 period = (io.dacRate + 2) & ~1u;
      cm.toWrap = cmClocks(period);
      cm.parity ^= 1;
      //64 * (BITRATE + 1) ticks after every second wrap (the moment STATUS bit 19 changes), plus 20 Count until AI_LENGTH shows it
      if(cm.parity) cm.toEdge = (s64)((u64)system.frequency() * min(64u * (io.bitRate + 1), period) / (2ull * system.videoFrequency())) + 20 * 4;
    }
  }
}

auto AI::main() -> void {
  if(headless.aiSync & 32) return cmMain();
""")
sub(AI + "ai.cpp", "  dac.period = system.frequency() / dac.frequency;\n  updateDecay();\n", "  dac.period = system.frequency() / dac.frequency;\n  cm = {};\n  cm.toEdge = cm.toFetch = -1;\n  updateDecay();\n")
sub(AI + "io.cpp", "    if(headless.aiSync & 1) {", "    if(headless.aiSync & 32) data.bit(0,17) = io.dmaCount ? (u32)io.dmaLength[0] : 0;\n    else if(headless.aiSync & 1) {")
sub(AI + "io.cpp", "    cpu.forceSynchronize();\n  }\n\n  debugger.io(Read", """    if((headless.aiSync & 32) && cm.running) {
      //low 16 bits: countdown. bit 19: changes once per wrap, 64 bit clocks and 4 ticks after it (Accu64 AIS2)
      s32 period = (io.dacRate + 2) & ~1u;
      s32 left = min<s64>(period - 1, (u64)max<s64>(0, cm.toWrap - ((s64)cpu.clock - Thread::clock)) * 2 * system.videoFrequency() / system.frequency());
      data.bit(0,15) = left;
      data.bit(19) = (left >= period - 64 * (s32)(io.bitRate + 1) - 4) ^ cm.parity;
    }
    cpu.forceSynchronize();
  }

  debugger.io(Read""")
sub(AI + "io.cpp", "    if(io.dmaCount < 2) {\n      if(io.dmaCount == 0) mi.raise(MI::IRQ::AI);\n", """    if((headless.aiSync & 32) && io.dmaCount < 2) {
      bool idle = io.dmaCount == 0;
      if(idle) mi.raise(MI::IRQ::AI);
      io.dmaLength[io.dmaCount] = length;
      io.dmaOriginPc[io.dmaCount] = cpu.ipu.pc;
      io.dmaCount++;
      cmRetire();
      //LEN-8 is first seen 8 to 29 Count after the store, LEN-16 26 to 42 (AOC1, no CPU load; up to 61 and 73 near a line start)
      if(io.dmaCount && idle && cm.held <= 2 && cm.toFetch < 0) cm.toFetch = (s64)cpu.clock - Thread::clock + 20 * 4;
    } else if(io.dmaCount < 2) {
      if(io.dmaCount == 0) mi.raise(MI::IRQ::AI);
""")
sub(AI + "io.cpp", "    io.dmaEnable = data.bit(0);\n", "    io.dmaEnable = data.bit(0);\n    if((headless.aiSync & 32) && io.dmaEnable && io.dmaCount && cm.held <= 2 && cm.toFetch < 0) cm.toFetch = (s64)cpu.clock - Thread::clock + 20 * 4;\n")
sub(AI + "io.cpp", "    if(frequency != dac.frequency) {\n      stream->setFrequency(dac.frequency);\n      updateDecay();\n    }\n", "    if(frequency != dac.frequency) {\n      stream->setFrequency(dac.frequency);\n      updateDecay();\n    }\n    if(headless.aiSync & 32) cmStart();\n")
sub(AI + "io.cpp", "    dac.precision = io.bitRate + 1;\n", "    dac.precision = io.bitRate + 1;\n    if(headless.aiSync & 32) cmStart();\n")
sub(AI + "serialization.cpp", "  if(s.reading()", """  s(cm.toWrap); s(cm.toEdge); s(cm.toFetch); s(cm.carry);
  s(cm.running); s(cm.parity); s(cm.held); s(cm.get);
  for(auto& w : cm.ring) s(w);

  if(s.reading()""")

RSP = "ares/n64/rsp/"
for op, name, f in ((0x2a, "SWL", "SW"), (0x2c, "SDL", "SB"), (0x2d, "SDR", "SH"), (0x2e, "SWR", "SW"), (0x2f, "CACHE", "SW")):
    sub(RSP + "interpreter.cpp", f"  op(0x{op:02x}, INVALID);  //{name}\n", f"  case 0x{op:02x}: cmWord(OP); if(headless.rspx & 1) return {f}(RT, RS, IMMi16); return;  //{name}, console: {f}\n")
    sub(RSP + "decoder.cpp", f"  op(0x{op:02x}, INVALID);  //{name}\n", f"  case 0x{op:02x}: {{ OpInfo info = {{}}; if(headless.rspx & 1) {{ RUse(RT); RUse(RS); Store; UsesDmem; }} return info; }}  //{name}\n")
sub(RSP + "interpreter.cpp", "  op(0x11, INVALID);  //COP1\n", "  case 0x11: cmWord(OP); if(cmMoves(OP)) return MTC0(RT, RDn); return;  //COP1\n")
sub(RSP + "decoder.cpp", "  op(0x11, INVALID);  //COP1\n", "  case 0x11: { OpInfo info = {}; if(cmMoves(instruction)) { RUse(RT); Load; Store; if(RD == 4) MayHalt; } return info; }  //COP1\n")
sub(RSP + "interpreter.cpp", "  op(0x05, INVALID);  //DMTC0\n", "  case 0x05: cmWord(OP); if(cmMoves(OP)) return MTC0(RT, RDn); return;  //DMTC0\n")
sub(RSP + "decoder.cpp", "  op(0x05, INVALID);  //DMTC0\n", "  case 0x05: { OpInfo info = {}; if(cmMoves(instruction)) { RUse(RT); Load; Store; if(RD == 4) MayHalt; } return info; }  //DMTC0\n")
sub(RSP + "interpreter.cpp", "auto RSP::INVALID() -> void {\n}", "auto RSP::INVALID() -> void {\n  cmWord(OP);\n}")
sub(RSP + "decoder.cpp", "auto RSP::decoderEXECUTE(u32 instruction) const -> OpInfo {\n", """//cm: words outside COP0 selector 4 that a console treats as a move to an SP register. Measured (Accu64 210, 211, 216, 217, 219-224):
//COP1 selectors 4, 5, 12, 13 and COP0 selector 5, all with rd 0 or 16. Other rd values are a guess.
static auto cmMoves(u32 w) -> bool {
  if(!(headless.rspx & 3)) return false;
  u32 major = w >> 26, rs = w >> 21 & 31, rd = w >> 11 & 31;
  bool form = major == 0x11 ? (rs == 4 || rs == 5 || rs == 12 || rs == 13) : major == 0x10 && rs == 5;
  return form && ((headless.rspx & 2) || rd == 0 || rd == 16);
}

static auto cmWord(u32 w) -> void {
  if(!headless.wordLog || headless.words.size() >= 4000000) return;
  headless.words.push_back({headless.rspTasks, (u32)rsp.ipu.pc, w, rsp.ipu.r[w >> 16 & 31].u32});
}

auto RSP::decoderEXECUTE(u32 instruction) const -> OpInfo {
""")
sub(RSP + "interpreter-scc.cpp", "auto RSP::MTC0(cr32& rt, u8 rd) -> void {\n", "auto RSP::MTC0(cr32& rt, u8 rd) -> void {\n  if((rd & 15) == 4) { headless.iobSeq = headless.rspSeq; headless.iobPc = ipu.pc; headless.iobOld = status.interruptOnBreak; }\n")
sub(RSP + "interpreter-ipu.cpp", "  if(status.interruptOnBreak) mi.raise(MI::IRQ::SP);\n", """  bool irq = status.interruptOnBreak;
  if((headless.rspx & 4) && headless.iobSeq + 1 == headless.rspSeq && u12(headless.iobPc + 4) == ipu.pc) irq = headless.iobOld;
  if(irq) mi.raise(MI::IRQ::SP);
""")
sub(RSP + "rsp.cpp", "  pipeline.address = ipu.pc;\n", "  headless.rspSeq++;\n  pipeline.address = ipu.pc;\n")
sub("ares/n64/rdp/io.cpp", "    data.bit( 6) = command.bufferBusy > 0;", "    data.bit( 6) = command.bufferBusy > 0 && !(headless.dpIdle && command.current >= command.end);")
for k, t in done.items():
    p = S / k
    if p.read_bytes().decode() != t:
        p.write_bytes(t.encode())

D, X = R / "verify/cm_ares", R / "verify/ax_ares"
h = (X / "hooks.hpp").read_text()
o = "  u64 aiCarry = 0;"
assert h.count(o) == 1
(D / "hooks.hpp").write_text(h.replace(o, """  // cm: console sound phase, undefined RSP words
  struct Word { u32 task, pc, word, rt; };
  s64 aiPhase = 0;
  u32 rspx = 0;
  bool wordLog = false;
  std::vector<Word> words;
  bool dpIdle = false;  // Accu64 scopes only
  u64 rspSeq = 0, iobSeq = 0;
  u32 iobPc = 0, iobOld = 0;
""" + o))
a = (X / "api.inc").read_text()
o = "  if(k == 3) N::headless.aiSync = v;\n"
assert a.count(o) == 1
(D / "api.inc").write_text(a.replace(o, o + "  if(k == 4) N::headless.aiPhase = v;\n  if(k == 5) N::headless.rspx = v;\n  if(k == 6) { N::headless.wordLog = v; N::headless.words.clear(); }\n  if(k == 7) N::headless.dpIdle = v;\n") + """
// cm: undefined RSP words that were executed: {task, pc, word, rt value}
API u32 n64_cm_words(u32* out, u32 at, u32 n) {
  auto& w = N::headless.words;
  if(out && at < w.size()) memcpy(out, w.data() + at, std::min<size_t>(n, w.size() - at) * sizeof(w[0]));
  return w.size();
}
""")
(D / "CMakeLists.txt").write_text((X / "CMakeLists.txt").read_text().replace("external/ax_src", "external/cm_src").replace("n64headless_ax", "n64headless_cm"))
(D / "build.sh").write_bytes((X / "build.sh").read_text().replace("verify/ax_ares", "verify/cm_ares").replace("n64headless_ax", "n64headless_cm").replace("-j 8", "-j 10").encode())
print("ok")
