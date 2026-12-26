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

  // cv: sound unit state and event log {kind, time low, time high, a, b}
  struct Cv { u64 t = 0, origin = 0, k = 0, open = 0; u32 on = 0, frames = 0, second = 0; } cv;
  s64 cvPhase = 0, cvParity = 0, cvOpen = 0, cvHz = 0, cvPi = 0, cvLag = 20;
  struct Ev { u32 kind, lo, hi, a, b; };
  std::vector<Ev> cvEv;
  auto cvLog(u32 k, u64 t, u32 a, u32 b) -> void { if(cvEv.size() < 200000) cvEv.push_back({k, (u32)t, (u32)(t >> 32), a, b}); }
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
