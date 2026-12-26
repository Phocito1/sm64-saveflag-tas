// Review copy of scripts/pool/code.cpp with the instruction limit as argument 6. N-05, IMEM route. From sound-driven derailed states that are about to load microcode from RDRAM (SP_RD_LEN to IMEM), replace the source address by a random
// 8-aligned RDRAM address, run on, and record every write of runs that end (BREAK) and spray little. RESEARCH ONLY (address forced).
//   code <bases.bin> <donors.bin> <seed> <seconds> <out prefix>
#include "rsp_pool.hpp"
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <map>
#include <set>
#include <string>
#include <unordered_set>
using namespace std;
struct Rng { u64 s; u32 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (s * 0x2545F4914F6CDD1DULL) >> 32; } u32 n(u32 k) { return u64(next()) * k >> 32; } };
struct Base { u32 list, n, big; char name[24]; vector<u8> ram, d, im; Rsp snap; unordered_set<u32> normal; };
struct St { Rsp s; u32 b, src, len; };
static const u32 LO = 0x1D7000, N = 0x1A000, RL = 0x1D8E00, RR = 0x1DA600, SL = 0x1DBE00;
int main(int c, char** v) {
  FILE* f = fopen(v[1], "rb"); u32 nb; fread(&nb, 4, 1, f); vector<Base> B(nb);
  for(auto& b : B) { fread(&b.list, 4, 1, f); fread(&b.n, 4, 1, f); fread(&b.big, 4, 1, f); fread(b.name, 1, 24, f); b.ram.resize(0x400000); b.d.resize(4096); b.im.resize(4096); fread(b.ram.data(), 1, 0x400000, f); fread(b.d.data(), 1, 4096, f); fread(b.im.data(), 1, 4096, f); }
  fclose(f); f = fopen(v[2], "rb"); fseek(f, 0, SEEK_END); u32 nd = _ftelli64(f) / (N + 16); fseek(f, 0, SEEK_SET); vector<u8> D(u64(nd) * (N + 16)); fread(D.data(), 1, D.size(), f); fclose(f);
  Rng R{u64(atoll(v[3])) * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL}; double secs = atof(v[4]); const u32 LIM = atoi(v[6]); FILE* out = fopen((string(v[5]) + ".txt").c_str(), "w");
  vector<St> S; vector<u8> save(N);
  for(auto& b : B) { auto& s = b.snap; s.ram = b.ram.data(); memcpy(s.d, b.d.data(), 4096); memcpy(s.im, b.im.data(), 4096); memset(s.r, 0, 128); memset(s.v, 0, sizeof s.v); memset(s.acc, 0, sizeof s.acc); for(auto x : {s.cl, s.ch, s.ccl, s.cch, s.ce}) memset(x, 0, 8);
    s.stopImem = false; s.logUndo = false; s.keepReads = false; for(u32 i = 0; i < b.n; i++) { u32 op = b.ram[b.list + 8 * i], a = Rsp::rd32(&b.ram[b.list + 8 * i + 4]); if(op == 1 || op == 3 || op == 5 || op == 6) b.normal.insert(a & 0xfffff8); }
    s.stopAtCmd = b.big + 1; s.run(0, 3000000); if(s.stop != S_HIT) return 1; s.stopAtCmd = 0; s.log.clear(); s.bad = s.vbad = s.rdp = 0; }
  for(u32 it = 0; S.size() < 300 && it < 60000; it++) { u32 bi = R.n(nb); Base& b = B[bi]; u8* ram = b.ram.data(); memcpy(save.data(), ram + LO, N); const u8* q = D.data() + u64(R.n(nd)) * (N + 16) + 16; memcpy(ram + RL, q + RL - LO, LO + N - RL);
    Rsp s = b.snap; s.logUndo = true; s.maxUndo = 40000; s.stopImem = true; s.run(0x10c, 300000); if(s.stop == S_IMEM && s.dra < 0x400000) { u32 k = 0; for(auto& x : S) if(x.b == bi) k++; if(k < 12) S.push_back({s, bi, s.dra, 0}); }
    s.rollback(); memcpy(ram + LO, save.data(), N); }
  map<u32, u32> src; set<u32> bs; for(auto& x : S) src[x.src]++, bs.insert(x.b); fprintf(out, "states %zu from %zu tasks, natural sources", S.size(), bs.size()); for(auto& [a, n] : src) fprintf(out, " %x:%u", a, n); fprintf(out, "\n");
  u64 runs = 0, stop[8] = {}, clean = 0, wr = 0, page[64] = {}, sprays = 0; map<string, u64> hit; auto t0 = clock();
  struct T { const char* n; u32 a, b; } T[] = {{"debug", 0x32D570, 0x32D588}, {"save", 0x2076F0, 0x207718}, {"savenum", 0x32DDD8, 0x32DDF0}, {"credits", 0x33B250, 0x33B250}, {"script", 0x0FA3B0, 0x0FA3C8}};
  if(!S.empty()) while(double(clock() - t0) / CLOCKS_PER_SEC < secs) { St& x = S[R.n(S.size())]; Rsp s = x.s; Base& b = B[x.b]; u32 a = R.n(0x400000 / 8) * 8; s.ram = b.ram.data(); s.log.clear(); s.undo.clear(); s.stopImem = false; s.logUndo = true; s.bad = s.vbad = s.rdp = 0;
    u32 sp = s.spa & 0xff8, len = 0xf78; for(auto& e : x.s.log) if(!e.write && e.sp & 0x1000) len = e.length; memcpy(s.im + sp, b.ram.data() + a, min<u32>({len + 8, 0x1000 - sp, 0x400000 - a}));
    u32 pc = x.s.nextPc; s.run(pc, LIM); runs++; stop[s.stop]++; u64 bytes = 0; bool w = false;
    for(auto& e : s.log) if(e.write && e.dram < 0x400000 && !(b.normal.count(e.dram & 0xfffff8) && !e.count)) bytes += u64(e.count + 1) * (e.length + 8), w = true;
    if(w && bytes > 0x4000) sprays++;
    if(s.stop == S_BREAK && bytes <= 0x4000) { clean++; if(w) { wr++; set<u32> d; for(auto& e : s.log) if(e.write && e.dram < 0x400000 && !(b.normal.count(e.dram & 0xfffff8) && !e.count) && d.insert(e.dram).second) { page[e.dram >> 16]++; for(auto& t : T) if(e.dram >= t.a && e.dram <= t.b) { hit[t.n]++; fprintf(out, "HIT %s src %06x base %s W%06x l%x c%u vbad %u rdp %u data %016llx\n", t.n, a, b.name, e.dram, e.length + 8, e.count + 1, s.vbad, s.rdp, (unsigned long long)Rsp::rd32(e.data) << 32 | Rsp::rd32(e.data + 4)); } } } }
    s.rollback(); }
  fprintf(out, "RUNS %llu BREAK %llu LIMIT %llu HALT %llu | clean %llu clean with a write below 4MB %llu | sprays %llu\nhits", runs, stop[1], stop[2], stop[6], clean, wr, sprays); for(auto& [k, n] : hit) fprintf(out, " %s:%llu", k.c_str(), n); fprintf(out, "\npages"); for(int i = 0; i < 64; i++) fprintf(out, " %02x:%llu", i, page[i]); fprintf(out, "\n"); fclose(out);
}
