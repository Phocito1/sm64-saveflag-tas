// Included inside namespace ares::Nintendo64 by the patched n64.hpp.
// Observation hooks for the headless host. None of them change emulation unless a callback does.
struct Headless {
  struct Dma { u32 write, dram, sp, length, count, skip, pc, task; };

  // controller 1: one movie entry is consumed per controller poll
  u32 pad = 0;
  u64 polls = 0;
  std::vector<u32> movie;

  // CPU breakpoints (interpreter only): one bit per RDRAM word
  bool cpuHook = false;
  std::vector<u8> cpuBits;
  void (*onCpu)(u32 pc) = nullptr;

  // RSP instruction callback (interpreter only)
  void (*onRsp)(u32 pc, u32 instruction) = nullptr;

  // rob_: event log and timing knobs (research only). ev = {kind, time low, time high, a, b, c}
  struct Ev { u32 kind; u32 lo, hi, a, b, c; };
  bool evLog = false;
  std::vector<Ev> ev;
  u64 total = 0;               // CPU clocks (187.5 MHz) handed out at the last synchronize
  s64 interleave = 2048 * 2;   // ares default (accuracy.hpp:10)
  s64 piExtra = 0;             // added to every PI DMA (clocks)
  s64 spExtra = 0;             // added to every SP DMA row (clocks)
  s64 aiSync = 0;              // 1 = AI_LEN reads give the up to date value
  auto log(u32 kind, u64 time, u32 a, u32 b, u32 c) -> void { if(evLog) ev.push_back({kind, (u32)time, (u32)(time >> 32), a, b, c}); }

  std::string isv;  // ISViewer text
  // cm: console sound phase, undefined RSP words
  struct Word { u32 task, pc, word, rt; };
  s64 aiPhase = 0;
  u32 rspx = 0;
  bool wordLog = false;
  std::vector<Word> words;
  bool dpIdle = false;  // Accu64 scopes only
  u64 rspSeq = 0, iobSeq = 0;
  u32 iobPc = 0, iobOld = 0;
  u64 aiCarry = 0;  // sound clock remainder
  bool dmaLog = false;
  u32 rspTasks = 0;
  u32 rdpSkip = 0;  // words left in the RDP command being consumed
  std::vector<Dma> dma;

  auto poll() -> u32 {
    if(polls < movie.size()) pad = movie[polls];
    else if(!movie.empty()) pad = 0;
    polls++;
    return pad;
  }

  auto cpuCheck(u64 address) -> void {
    u32 word = ((u32)address & 0x7fffff) >> 2;
    if((cpuBits[word >> 3] >> (word & 7)) & 1) onCpu((u32)address);
  }
};
inline Headless headless;

