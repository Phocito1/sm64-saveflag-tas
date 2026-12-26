// Store, load and call watch for the CPU corruption hunt (scripts/cor_*.py). Observation only.
// Included inside namespace ares::Nintendo64 after hooks.hpp; bodies are in cor_impl.hpp (needs the CPU).
struct Cor {
  struct Event { u32 kind, pc, ra, addr, value, region, poll, sp; };  // kind: N new region, C new code, W wild store, T text store, S store to freed object,
                                                                     // D known load in a new region, F float to integer beyond +-32768 at a new place, R wild load, L load from freed object, J odd call, X exception
  bool on = false, flag = false;
  u32 pc = 0;
  std::vector<u16> region;      // one id per RDRAM word (4 MB)
  std::vector<u8> kind;         // per region id: 1 text, 2 object pool
  std::vector<u8> func;         // bit per word: known function start
  std::vector<u64> table;       // open addressing set of 64-bit keys
  u32 used = 0;
  std::vector<Event> events;
  u32 objPool = 0, objCount = 240, objSize = 0x260;
  u32 poolAlloc = 0, poolFree = 0, poolPop = 0, headL = 0, headR = 0;
  u32 allocRa = 0, allocSize = 0, relabelRa = 0;
  std::vector<u32> callsites;   // region id 40000 + i belongs to the main_pool_alloc call returning to callsites[i]
  struct Watch { u32 addr, size; s64 lo, hi; u32 loPoll, hiPoll; };
  std::vector<Watch> watches;
  std::vector<u8> watchBits;
  u32 gfxHead = 0, gfxEnd = 0;
  u32 unload = 0;                 // unload_object: a call to it starts a new generation of its slot
  std::vector<u16> ptrGen;        // per word: generation of the slot a stored object pointer pointed to (0 unknown)
  std::vector<u16> slotGen;
  auto slotOf(u32 v) -> s32 { u32 d = v - objPool; return d < objCount * objSize && d % objSize == 0 ? (s32)(d / objSize) : -1; }
  auto retag() -> void;
  u64 stores = 0, loads = 0;
  std::vector<float> fmax;        // per code word: largest |value| given to a float to integer conversion there

  auto add(u64 key) -> bool {   // true if it was new
    u64 h = key * 0x9E3779B97F4A7C15ull >> 40 & table.size() - 1;
    while(table[h]) { if(table[h] == key) return false; h = h + 1 & table.size() - 1; }
    if(used * 2 > table.size()) return false;
    table[h] = key; used++;
    return true;
  }
  auto step(u32 address, u32 instruction) -> void;
  auto store(u32 vaddr, u32 size, u64 data) -> void;
  auto load(u32 vaddr, u32 size) -> void;
  auto exception(u32 code, u32 at) -> void;
  auto log(u32 kind, u32 addr, u32 value, u32 reg) -> void;
  auto relabel() -> void;
};
inline Cor cor;
