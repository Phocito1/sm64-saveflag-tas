// S-20 (track COPY): the program copy write straight from the pixels, no RSP state. Build: python scripts/pc_build.py pc_scan
// After the long read of the first derailed task all of DMEM is one picture row that starts at R = list end + 0x1FD808 for DMEM 0x380.
// Next command: w0 w1 at DMEM 0x380; handler = halfword at DMEM 0x10 + (w0 >> 23 & 0xFE); pc = value & 0xFFC.
// cmd_SAVEBUFF starts at 0x254; 0x250 is the harmless delay slot before it. Then: length L = halfword 0x364 (0 = nothing), target = word 0x320 + 4 * (w1 >> 24) plus w1 & 0xFFFFFF, source = halfword 0x362.
#include <cstdint>
#include <cstring>
#include <thread>
#include <vector>
#include <atomic>
#include <mutex>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
#define API extern "C" __declspec(dllexport)
static inline u32 b16(const u8* p) { return p[0] << 8 | p[1]; }
static inline u32 b32(const u8* p) { return u32(p[0]) << 24 | p[1] << 16 | p[2] << 8 | p[3]; }
static inline u32 at(u32 dm) { return (dm - 0x380) & 0xFFF; }
// strip: picture bytes from line row0 on, FB1 = 0x3B5000. Returns false when the row is outside the strip.
struct Ev { u32 pic, E, T, src, L, h, w0, w1; };
static inline int one(const u8* s, u32 row0, u32 n, u32 E, Ev& e) {
  u32 o = E + 0x1FD808 - 0x3B5000 - 640 * row0; if(o + 4096 > n) return -1;
  const u8* r = s + o; u32 w0 = b32(r); e.h = b16(r + 0xC90 + (w0 >> 23 & 0xFE)); u32 pc = e.h & 0xFFC; if(pc != 0x250 && pc != 0x254) return 0;
  e.w0 = w0; e.w1 = b32(r + 4); e.L = b16(r + at(0x364)); e.src = b16(r + at(0x362)); e.T = (b32(r + at(0x320 + ((e.w1 >> 24) << 2))) + (e.w1 & 0xFFFFFF)) & 0xFFFFF8; e.E = E; return e.L ? 1 : 0; }
API int pc_one(const u8* s, u32 row0, u32 n, u32 E, u32* o) { Ev e{}; int k = one(s, row0, n, E, e); memcpy(o, &e, sizeof e); return k; }
// all events of m strips of n bytes each; hist[4096]: handler pcs; tally[0] = rows looked at
API int pc_scan(const u8* s, int m, u32 row0, u32 n, const u32* Es, int ne, u32* out, int max, u64* hist, u64* tally, int threads) {
  std::atomic<int> next{0}, hits{0}; std::mutex mu;
  auto job = [&] { std::vector<u64> h(4096); u64 t = 0;
    for(int j; (j = next++) < m; ) for(int x = 0; x < ne; x++) { Ev e{}; int k = one(s + size_t(j) * n, row0, n, Es[x], e); if(k < 0) continue; t++; h[e.h & 0xFFC]++; if(k) { e.pic = j; int q = hits++; if(q < max) memcpy(out + 8 * q, &e, 32); } }
    std::lock_guard<std::mutex> l(mu); for(int i = 0; i < 4096; i++) hist[i] += h[i]; tally[0] += t; };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join(); return hits; }
