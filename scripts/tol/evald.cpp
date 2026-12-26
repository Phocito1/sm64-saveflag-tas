// Offline, RESEARCH ONLY. DLL for scripts/tol_farm.py: does a natural picture give a write into the tolerant pool at any reachable list end?
//   int tol_load(path of tasks.bin)                              number of usable captured tasks (states at the list-end read)
//   int tol_eval(strip, lo, hi, pool, npool, out, max, tally)    strip = framebuffer 1 lines 158 to 195; lo, hi = list ends; pool = (first, last) start
//        addresses; out = 8 words per hit: task, list end, address, length, rows, stop, first data word, second data word. tally: 4 counters
#include "rsp_fast.hpp"
#include <cstdio>
#include <cstdlib>
#define API extern "C" __declspec(dllexport)
struct Base { std::vector<u8> ram; Rsp s; u32 E; };
static std::vector<Base*> B;
static const u32 S = 640 * 38, FB = 0x3b5000, TOP = FB + 640 * 158;
API int tol_load(const char* path) {
  FILE* f = fopen(path, "rb"); if(!f) return -1;
  u32 n; fread(&n, 4, 1, f);
  for(u32 i = 0; i < n; i++) {
    u32 h[2]; fread(h, 4, 2, f); Base* b = new Base; b->ram.resize(0x400000); Rsp& g = b->s;
    fread(b->ram.data(), 1, 0x400000, f); fread(g.d, 1, 4096, f); fread(g.im, 1, 4096, f);
    memset(g.r, 0, 128); memset(g.v, 0, sizeof g.v); memset(g.acc, 0, sizeof g.acc); memset(g.cl, 0, 8); memset(g.ch, 0, 8); memset(g.ccl, 0, 8); memset(g.cch, 0, 8); memset(g.ce, 0, 8);
    g.ram = b->ram.data(); g.stopLong = false; g.stopEnd = true; g.stopImem = false; g.keepReads = false; g.logUndo = false;
    int why = g.run(0, 5000000);
    if(why != S_LONG || (g.spa & 0xfff) != 0x380) { delete b; continue; }
    b->E = g.dra; g.logUndo = true; g.stopEnd = false; g.maxLog = 200; g.log.clear(); B.push_back(b);
  }
  fclose(f); return B.size();
}
API int tol_eval(const u8* strip, u32 lo, u32 hi, const u32* pool, int np, u32* out, int max, u32* tally) {
  static Rsp g; int n = 0;
  for(u32 t = 0; t < B.size(); t++) {
    Base& b = *B[t]; u8* ram = b.ram.data();
    for(u32 e = lo; e <= hi; e += 8) {
      u32 R = e + 0x1fd808; if(R < TOP || R + 0x1000 > TOP + S) continue;
      memcpy(ram + TOP, strip, S);
      g = b.s; const u8* row = strip + (R - TOP);
      for(u32 i = 0; i < 0x1000; i++) g.d[(0x380 + i) & 0xfff] = row[i];
      g.dra = (R + 0x1000) & 0xffffff;
      s32 d = s32(e) - s32(b.E); g.r[28] += d;      // the list pointer register
      int why = g.run(b.s.stopPc + 4, 30000);
      tally[0]++; if(why == S_BREAK) tally[1]++;
      bool in = false;
      for(auto& w : g.log) if(w.write) {
        if(w.dram >= 0x25c00 && w.dram < 0x38f800) in = true;
        if(w.count) continue;
        for(int k = 0; k < np; k++) if(w.dram >= pool[2 * k] && w.dram <= pool[2 * k + 1]) {
          tally[3]++;
          if(n < max) { u32* o = out + 8 * n++; o[0] = t, o[1] = e, o[2] = w.dram, o[3] = w.length + 8, o[4] = w.count + 1, o[5] = why, o[6] = Rsp::rd32(w.data), o[7] = Rsp::rd32(w.data + 4); }
        }
      }
      if(in) tally[2]++;
      g.rollback();
    }
  }
  return n;
}
