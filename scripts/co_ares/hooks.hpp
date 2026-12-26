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
  u32 rspTasks = 0;
  // co_ (S-14): console variations, all at rest = 0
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
  auto log(u32 kind, u64 time, u32 a, u32 b, u32 c) -> void { if(evLog) ev.push_back({kind, (u32)time, (u32)(time >> 32), a, b, c}); }

  bool dmaLog = false;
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

