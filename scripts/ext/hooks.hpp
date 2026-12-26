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

#include <cor.hpp>
