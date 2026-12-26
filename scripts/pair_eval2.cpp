// N-06: offline outcome f(picture, sound). DLL. Build: scripts/pair_build.ps1. Uses the interpreter scripts/pool/rsp_pool.hpp (checked against ares there and in pair_model.py).
//   pe_add(ram 4 MB, dmem, imem)  runs the audio task up to the derailed list-end read; keeps the state. Returns id, or -1 if that read does not come.
//   pe_info(id, out[3])           list end, 64-bit hash of the RSP state at that read (registers, vectors, accumulators, flags, DMEM)
//   pe_eval(id, fb1, out, max, info)   gives the RSP this framebuffer 1 (0x25800 bytes) and goes on. out: 5 words per write (address, bytes, rows - 1, first 2 data words)
//   pe_scan(ids, n, fbs, m, lo, hi, out, max)   all n x m pairs; hits = writes with count 0 that start in lo..hi: 6 words (sound, picture, address, bytes, stop, index of write)
#include "pool/rsp_pool.hpp"
#include <thread>
#include <atomic>
#include <mutex>
#define API extern "C" __declspec(dllexport)
static const u32 HA = 0x1C0000, HN = 0x47000, FB = 0x3B5000, FN = 0x25800;   // audio heap and what follows, framebuffer 1
struct Base { std::vector<u8> heap; Rsp s; u32 E; u64 h; };
static std::vector<Base*> B; static std::vector<u8> ram0;
static u64 fnv(u64 h, const void* p, size_t n) { const u8* q = (const u8*)p; for(size_t i = 0; i < n; i++) h = (h ^ q[i]) * 1099511628211ull; return h; }
API void pe_clear() { for(auto b : B) delete b; B.clear(); }
API int pe_add(const u8* ram, const u8* d, const u8* im) {
  std::vector<u8> r(ram, ram + 0x400000); if(ram0.empty()) ram0 = r;
  Base* b = new Base; Rsp& g = b->s; g.ram = r.data(); memcpy(g.d, d, 4096); memcpy(g.im, im, 4096);
  memset(g.r, 0, 128); memset(g.v, 0, sizeof g.v); memset(g.acc, 0, sizeof g.acc); memset(g.cl, 0, 8); memset(g.ch, 0, 8); memset(g.ccl, 0, 8); memset(g.cch, 0, 8); memset(g.ce, 0, 8);
  g.stopImem = false; g.stopEnd = true; g.keepReads = false; g.logUndo = false;
  int why = g.run(0, 5000000);
  if(why != S_LONG || (g.spa & 0xfff) != 0x380) { delete b; return -1; }
  b->E = g.dra; b->heap.assign(r.begin() + HA, r.begin() + HA + HN);
  u64 h = 1469598103934665603ull; h = fnv(h, g.r, 128); h = fnv(h, g.v, sizeof g.v); h = fnv(h, g.acc, sizeof g.acc); h = fnv(h, g.cl, 8); h = fnv(h, g.ch, 8); h = fnv(h, g.ccl, 8); h = fnv(h, g.cch, 8); h = fnv(h, g.ce, 8); b->h = fnv(h, g.d, 4096);
  g.stopEnd = false; g.logUndo = true; g.log.clear(); g.undo.clear(); g.maxUndo = 20000; B.push_back(b); return B.size() - 1;
}
API void pe_info(int id, u64* out) { out[0] = B[id]->E; out[1] = B[id]->h; out[2] = B[id]->s.stopPc; }
API void pe_regs(int id, u32* r, s16* v) { memcpy(r, B[id]->s.r, 128); memcpy(v, B[id]->s.v, 256); }
API void pe_poke(int id, int reg, u32 val, int vec, int lane) { if(vec < 0) B[id]->s.r[reg] = val; else B[id]->s.v[vec][lane] = val; }   // offline sensitivity test only
struct Work { std::vector<u8> ram; Rsp g; };
static int one(Work& w, Base& b, u32 limit) {
  w.g = b.s; w.g.ram = w.ram.data(); int why = w.g.run(b.s.stopPc, limit); return why;
}
API int pe_eval(int id, const u8* fb, u32* out, int max, u32* info) {
  static Work w; if(w.ram.empty()) w.ram = ram0;
  Base& b = *B[id]; memcpy(w.ram.data() + HA, b.heap.data(), HN); memcpy(w.ram.data() + FB, fb, FN);
  info[0] = one(w, b, 1000000); info[1] = w.g.vbad; info[2] = w.g.instr; int n = 0;
  for(auto& q : w.g.log) if(q.write && n < max) { u32* o = out + 5 * n++; o[0] = q.dram, o[1] = q.length + 8, o[2] = q.count, o[3] = Rsp::rd32(q.data), o[4] = Rsp::rd32(q.data + 4); }
  w.g.rollback(); return n;
}
API int pe_scan(const int* ids, int n, const u8* fbs, int m, u32 lo, u32 hi, u32* out, int max, int threads, u64* tally, u32 mask) {
  std::atomic<int> next{0}, hits{0}; std::atomic<u64> ev{0}, ends{0}, bank{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; u64 e = 0, en = 0, bk = 0;
    for(int i; (i = next++) < n; ) { Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN);
      for(int j = 0; j < m; j++) { memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN); int why = one(w, b, 100000); e++; en += why == S_BREAK; int k = 0; bool bb = false;
        for(auto& q : w.g.log) if(q.write) { if(!q.count) { if(q.dram >> 16 == lo >> 16) bb = true;
            if((q.dram & mask) >= lo && (q.dram & mask) <= hi) { std::lock_guard<std::mutex> l(mu); int h = hits++; if(h < max) { u32* o = out + 6 * h; o[0] = ids[i], o[1] = j, o[2] = q.dram, o[3] = q.length + 8, o[4] = why, o[5] = k; } } } k++; }
        bk += bb; w.g.rollback(); } }
    ev += e; ends += en; bank += bk; };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  tally[0] = ev, tally[1] = ends, tally[2] = bank; return hits;
}
static u32 endsLimit = 60000; API void pe_limit(u32 x) { endsLimit = x; }
// Every picture at every list end elo..ehi (steps of 8) with every RSP state: the list end is changed by hand (dra, r2, r28), so a hit is a pair of a picture and
// a list end that still has to be reached. out: 7 words (state, picture, list end, address, bytes, stop, index of write)
API int pe_ends(const int* ids, int n, const u8* fbs, int m, u32 elo, u32 ehi, u32 lo, u32 hi, u32 mask, u32* out, int max, int threads, u64* tally) {
  std::atomic<int> next{0}, hits{0}; std::atomic<u64> ev{0}, ends{0}, bank{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; u64 e = 0, en = 0, bk = 0; Base c;
    for(int j; (j = next++) < m; ) { memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      for(int i = 0; i < n; i++) { Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s;
        for(u32 E = elo; E <= ehi; E += 8) { u32 d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
          int why = one(w, c, endsLimit); e++; en += why == S_BREAK; int k = 0; bool bb = false;
          for(auto& q : w.g.log) if(q.write) { if(!q.count) { if(q.dram >> 16 == 0x20) bb = true;
              if((q.dram & mask) >= lo && (q.dram & mask) <= hi) { std::lock_guard<std::mutex> l(mu); int h = hits++; if(h < max) { u32* o = out + 7 * h; o[0] = ids[i], o[1] = j, o[2] = E, o[3] = q.dram, o[4] = q.length + 8, o[5] = why, o[6] = k; } } } k++; }
          bk += bb; w.g.rollback(); } } }
    ev += e; ends += en; bank += bk; };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  tally[0] = ev, tally[1] = ends, tally[2] = bank; return hits;
}API int pe_trace(int id, const u8* fb, u32 E, u32* out, int max) {      // all DMAs after the list-end read: write, dram, sp, length, count, skip, return address, first data word
  static Work w; if(w.ram.empty()) w.ram = ram0; Base& b = *B[id]; memcpy(w.ram.data() + HA, b.heap.data(), HN); memcpy(w.ram.data() + FB, fb, FN);
  Base c; c.s = b.s; u32 d = E - b.E; c.s.dra = E; c.s.r[2] += d; c.s.r[28] += d; c.s.keepReads = true; one(w, c, 200000); int n = 0;
  for(auto& q : w.g.log) if(n < max) { u32* o = out + 8 * n++; o[0] = q.write, o[1] = q.dram, o[2] = q.sp, o[3] = q.length + 8, o[4] = q.count, o[5] = q.skip, o[6] = q.ra, o[7] = Rsp::rd32(q.data); }
  w.g.rollback(); return n;
}
API void pe_acc(int id, s64* a) { memcpy(a, B[id]->s.acc, 64); }

API void pe_bump(int id, s64 x) { for(int k = 0; k < 8; k++) B[id]->s.acc[k] += x; }   // offline sensitivity test only
