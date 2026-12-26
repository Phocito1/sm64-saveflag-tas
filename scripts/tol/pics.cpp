// Offline, RESEARCH ONLY. What does the derailed RSP write for every natural picture at every possible list end?
//   pics.exe <tasks.bin> <pics.bin> <task index> <out.txt> [limit] [all]
// The captured task runs in the interpreter of scripts/smp up to the list-end read. Then, for each picture and each 8-byte shift, the picture is
// placed so that the read fetches that part of it, and the run goes on to BREAK or the limit. One line per run with a write between the depth
// buffer and the framebuffers: P <pic> <row offset in the picture strip> <stop> then writes addr:len:count:data16
#include "rsp_fast.hpp"
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
static std::vector<u8> rd(const char* p) {
  FILE* f = fopen(p, "rb"); if(!f) { printf("no file %s\n", p); exit(1); }
  fseek(f, 0, 2); size_t n = _ftelli64(f); fseek(f, 0, 0); std::vector<u8> v(n); fread(v.data(), 1, n, f); fclose(f); return v;
}
static Rsp g, s0;
int main(int c, char** a) {
  auto T = rd(a[1]), P = rd(a[2]); u32 ti = atoi(a[3]), np = *(u32*)P.data(); FILE* out = fopen(a[4], "w"); u32 limit = c > 5 ? atoi(a[5]) : 60000;
  const u32 S = 640 * 38, FB = 0x3b5000, TOP = FB + 640 * 158, SZ = 8 + 0x400000 + 8192;
  u8* t = T.data() + 4 + size_t(ti) * SZ; std::vector<u8> ram(t + 8, t + 8 + 0x400000);
  g.ram = ram.data(); memcpy(g.d, t + 8 + 0x400000, 4096); memcpy(g.im, t + 8 + 0x401000, 4096);
  g.stopLong = false; g.stopEnd = true; g.stopImem = false; g.keepReads = false; g.logUndo = false;
  int why = g.run(0, 5000000); u32 E = g.dra;
  if(why != S_LONG || (g.spa & 0xfff) != 0x380) { fprintf(out, "no list-end read: stop %d pc %x dra %x spa %x\n", why, g.stopPc, g.dra, g.spa); return 1; }
  u32 R = E + 0x1fd808; fprintf(out, "# task %u list end %x row %x line %u pictures %u\n", ti, E, R, (R - FB) / 640, np);
  s0 = g; s0.logUndo = true; s0.stopEnd = false; s0.maxLog = 400; s0.log.clear();
  std::map<std::string, u64> n; const char* nm[] = {"", "BREAK", "LIMIT", "UNIMP", "LONG", "IMEM", "HALT", "HIT", "BIG"};
  // rows for list ends 0x1d0c28 to 0x1d47d8 (seen in natural derails)
  bool all = c > 6; u32 lo = 0x3ce430 - TOP, hi = std::min<u32>(0x3d1fe0 - TOP, S - 0x1000);
  for(u32 p = 0; p < np; p++) for(u32 o = lo; o <= hi; o += 8) {
    const u8* row = P.data() + 4 + size_t(p) * S + o; g = s0; g.ram = ram.data();
    memcpy(ram.data() + R - o, row - o, S);  // the whole strip, so that later reads see the picture too
    for(u32 i = 0; i < 0x1000; i++) g.d[(0x380 + i) & 0xfff] = row[i];
    g.dra = (R + 0x1000) & 0xffffff;
    why = g.run(s0.stopPc + 4, limit); n["runs"]++; n[nm[why]]++; if(why == 1) { u32 k = 0; while((1u << k) < g.instr) k++; char q[32]; snprintf(q, sizeof q, "break in 2^%02u instr", k); n[q]++; }
    std::string s; int k = 0; bool any = false, low = false; char b[128];
    for(auto& e : g.log) if(e.write) {
      any = true; if(e.dram < 0x38f800 && e.dram >= 0x25c00) low = true;
      if(k++ < 6) { snprintf(b, sizeof b, " %06x:%x:%u:", e.dram, e.length + 8, e.count + 1); s += b; for(int i = 0; i < 16; i++) { snprintf(b, sizeof b, "%02x", e.data[i]); s += b; } }
    }
    if(any) n["writes"]++; if(all && !low) fprintf(out, "Q %u %x %s%s\n", p, o, nm[why], s.c_str());
    if(low) { n["0x25c00-0x38f800"]++; if(why == 1) n["0x25c00-0x38f800, ends"]++; fprintf(out, "P %u %x %s%s\n", p, o, nm[why], s.c_str()); }
    g.rollback();
  }
  for(auto& [k, v] : n) fprintf(out, "# %s %llu\n", k.c_str(), v);
  fclose(out); return 0;
}
