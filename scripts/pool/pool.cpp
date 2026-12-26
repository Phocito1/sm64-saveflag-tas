// N-05 pool study, offline. Takes captured derailed audio tasks (made by export.py), runs the real microcode up to the first oversized command,
// then swaps in other natural sound memory (reverb ring, sample DMA slots, the current note's samples) and lets the microcode run on, with
// reserved opcodes doing nothing (as ares) and list-end reads fetching the real picture of the dump. Records EVERY unusual write of clean runs.
// RESEARCH ONLY: nothing here is an input-reachability claim.
//   pool <bases.bin> <donors.bin> <seed> <seconds> <mode> <out prefix> [base index or -1] [limit]
// mode bits: 1 donor ring, 2 donor DMA slots, 4 rotate the ring, 8 donor samples in the note's TEMP buffer, 16 move the note to another slot.
//            0 = one plain run per base (self test, prints the result)
#include "rsp_pool.hpp"
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <string>
#include <unordered_set>
#include <map>
#include <set>
using namespace std;
struct Rng { u64 s; u32 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (s * 0x2545F4914F6CDD1DULL) >> 32; } u32 n(u32 k) { return u64(next()) * k >> 32; } };
struct Smp { u32 off, len, id; float tune; };
struct Rec { u32 run; u16 base, donor; u32 dram, sp; u16 length, count, skip, flags; u8 data[24]; };   // flags: 1 vector op skipped, 2 rdp, 4 IMEM loaded, 8 long read seen, 16 more than 4 addresses
static const u32 LO = 0x1D7000, N = 0x1A000, RL = 0x1D8E00, RR = 0x1DA600, SL = 0x1DBE00;
struct Base { u32 list, n, big; char name[24]; vector<u8> ram, d, im; Rsp snap; unordered_set<u32> normal; vector<u32> dirtyLines; };
int main(int c, char** v) {
  FILE* f = fopen(v[1], "rb"); u32 nb; fread(&nb, 4, 1, f); vector<Base> B(nb);
  for(auto& b : B) { fread(&b.list, 4, 1, f); fread(&b.n, 4, 1, f); fread(&b.big, 4, 1, f); fread(b.name, 1, 24, f); b.ram.resize(0x400000); b.d.resize(4096); b.im.resize(4096); fread(b.ram.data(), 1, 0x400000, f); fread(b.d.data(), 1, 4096, f); fread(b.im.data(), 1, 4096, f); }
  fclose(f);
  f = fopen(v[2], "rb"); fseek(f, 0, SEEK_END); u32 nd = _ftelli64(f) / (N + 16); fseek(f, 0, SEEK_SET); vector<u8> D(u64(nd) * (N + 16)); fread(D.data(), 1, D.size(), f); fclose(f);
  vector<Smp> S; vector<s16> W; vector<double> cum; { FILE* g = fopen("C:/data/N64/runs/smp/samples.bin", "rb"); u32 ns, tot; fread(&ns, 4, 1, g); S.resize(ns); fread(S.data(), sizeof(Smp), ns, g); fread(&tot, 4, 1, g); W.resize(tot); fread(W.data(), 2, tot, g); fclose(g); double a = 0; for(auto& x : S) cum.push_back(a += x.len); }
  auto wpick = [&](Rng& r) { double u = r.next() / 4294967296.0 * cum.back(); return min<u32>(lower_bound(cum.begin(), cum.end(), u) - cum.begin(), S.size() - 1); };
  Rng R{u64(atoll(v[3])) * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL}; double secs = atof(v[4]); int mode = atoi(v[5]); string pre = v[6]; int only = c > 7 ? atoi(v[7]) : -1; u32 limit = c > 8 ? atoi(v[8]) : 450000;
  for(auto& b : B) { auto& s = b.snap; s.ram = b.ram.data(); memcpy(s.d, b.d.data(), 4096); memcpy(s.im, b.im.data(), 4096); memset(s.r, 0, 128); memset(s.v, 0, sizeof s.v); memset(s.acc, 0, sizeof s.acc); for(auto x : {s.cl, s.ch, s.ccl, s.cch, s.ce}) memset(x, 0, 8);
    s.stopImem = false; s.logUndo = false; s.keepReads = false;
    for(u32 i = 0; i < b.n; i++) { u32 op = b.ram[b.list + 8 * i], a = Rsp::rd32(&b.ram[b.list + 8 * i + 4]); if(op == 1 || op == 3 || op == 5 || op == 6) b.normal.insert(a & 0xfffff8); }
    s.stopAtCmd = b.big + 1; s.run(0, 3000000); if(s.stop != S_HIT) { printf("base %s prefix stop %d\n", b.name, s.stop); return 1; } s.stopAtCmd = 0; s.log.clear(); s.undo.clear(); s.bad = s.vbad = s.rdp = 0; s.imemDirty = false; }
  FILE* out = fopen((pre + ".rec").c_str(), "ab"); u64 runs = 0, stop[8] = {}, clean = 0, low = 0, recs = 0, imemRuns = 0, imemLow = 0, imemClean = 0, imemCleanLow = 0, vb = 0; map<u32, u64> perBase, perClean, perHit; map<u32, u64> isrc; vector<u8> save(N); u64 instr = 0; auto t0 = clock();
  Rsp s; u32 plain = 0;
  while(mode ? double(clock() - t0) / CLOCKS_PER_SEC < secs : plain < nb) {
    u32 bi = mode ? (only >= 0 ? only : R.n(nb)) : plain++; Base& b = B[bi]; u8* ram = b.ram.data(); memcpy(save.data(), ram + LO, N);
    u32 di = nd ? R.n(nd) : 0; const u8* q = D.data() + u64(di) * (N + 16) + 16;
    s = b.snap; s.logUndo = true; s.ram = ram; s.maxUndo = 40000;
    if(mode & 1) { u32 rot = mode & 4 ? R.n(192) * 0x20 : 0; for(u32 ch : {RL, RR}) { u32 o = ch - LO; memcpy(ram + ch, q + o + rot, 0x1800 - rot); memcpy(ram + ch + 0x1800 - rot, q + o, rot); } }
    if(mode & 2) memcpy(ram + SL, q + SL - LO, LO + N - SL);
    u32 src = mode & 8 ? R.n(6) : 0; if(src >= 3) { const Smp& m = S[wpick(R)]; u32 p = R.n(m.len); double fq = pow(2, R.n(4096) / 1024.0 - 2); for(u32 i = 0; i < 0xa0; i++) { double x = p + i * fq; u32 j = u32(x); double fr = x - j; auto at = [&](u32 k) { return k < m.len ? double(W[m.off + k]) : 0.0; }; s.sh(0x5c0 + 2 * i, u16(s16(at(j) * (1 - fr) + at(j + 1) * fr))); } }
    if(src == 2) { u32 dj = R.n(nd), o = R.n(0x1800 / 2 - 0x120) * 2, sh = R.n(3); const u8* z = D.data() + u64(dj) * (N + 16) + 16 + (R.n(2) ? RL : RR) - LO + o; for(u32 i = 0; i < 0x120; i += 2) { s16 x = s16(z[i] << 8 | z[i + 1]); s.sh(0x5c0 + i, u16(Rsp::csat(s32(x) << sh))); } }
    if(mode & 16 && R.n(2)) { s32 k = s32(R.n(16)); u32 chunk = s.r[29]; for(u32 a = chunk; a < 0x4c0; a += 8) { u32 op = s.d[a], w = Rsp::rd32(s.d + a + 4); if((op == 4 || op == 5 || op == 6) && w >= 0x1d7400 && w < RL) { u32 base = 0x1d7740 - 0x190 * 2; u32 rel = (w - base) % 0x190; u32 nw = base + rel + 0x190 * k; if(nw < RL) Rsp::wr32(s.d + a + 4, nw); } } }
    u32 pc = 0x10c; auto c0 = clock(); s.run(pc, limit); auto c1 = clock(); if(getenv("PROF") && c1 - c0 > 20) printf("slow run %s %ld ms instr %u undo %zu log %zu stop %d\n", b.name, long(c1 - c0), s.instr, s.undo.size(), s.log.size(), s.stop); runs++; stop[s.stop]++; perBase[bi]++; instr += s.instr;
    bool im = false, ilow = false; u32 il = 0; bool lng = false; u64 bytes = 0; vector<const Dma*> w; set<u32> da;
    for(auto& e : s.log) { if(!e.write) { if(e.sp & 0x1000) { im = true; if(e.dram < 0x400000) ilow = true; if(!il) { il = 1; isrc[e.dram >> 12]++; } } if(e.count == 255) lng = true; continue; }
      if(b.normal.count(e.dram & 0xfffff8) && !e.count) continue; if(e.dram >= 0x400000) continue; w.push_back(&e); da.insert(e.dram); bytes += u64(e.count + 1) * (e.length + 8); }
    imemRuns += im; imemLow += ilow; if(s.vbad) vb++;
    if(!mode) { printf("base %u %s big %u: stop %d pc %03x instr %u bad %u vbad %u writes", bi, b.name, b.big, s.stop, s.stopPc, s.instr, s.bad, s.vbad); int k = 0; for(auto e : w) if(k++ < 8) printf(" %06x<%03x l%x c%u", e->dram, e->sp, e->length + 8, e->count); printf(" (%zu)\n", w.size()); }
    if(s.stop == S_BREAK && bytes <= 0x4000) { clean++; perClean[bi]++; imemClean += im; imemCleanLow += ilow; if(!w.empty()) { low++; perHit[bi]++; }
      set<u64> done; for(auto e : w) { if(!done.insert(u64(e->dram) << 20 | e->length << 8 | e->count).second) continue; Rec r{}; r.run = runs; r.base = bi; r.donor = di; r.dram = e->dram; r.sp = e->sp; r.length = e->length + 8; r.count = e->count + 1; r.skip = e->skip; r.flags = (s.vbad ? 1 : 0) | (s.rdp ? 2 : 0) | (im ? 4 : 0) | (lng ? 8 : 0) | (da.size() > 4 ? 16 : 0); memcpy(r.data, e->data, 24); fwrite(&r, sizeof r, 1, out); recs++; } }
    s.rollback(); memcpy(ram + LO, save.data(), N);
  }
  fclose(out); f = fopen((pre + ".txt").c_str(), "a");
  fprintf(f, "RUNS %llu mode %d seed %s bases %u donors %u limit %u | BREAK %llu LIMIT %llu HALT %llu | clean %llu clean with a write below 4MB %llu records %llu | IMEM load %llu from RDRAM %llu clean %llu clean from RDRAM %llu | vector op skipped %llu | instr/run %.0f\n", runs, mode, v[3], nb, nd, limit, stop[1], stop[2], stop[6], clean, low, recs, imemRuns, imemLow, imemClean, imemCleanLow, vb, double(instr) / max<u64>(1, runs));
  for(auto& [k, n] : perBase) fprintf(f, "BASE %u %s runs %llu clean %llu writing %llu\n", k, B[k].name, n, perClean[k], perHit[k]);
  fprintf(f, "IMEMSRC"); for(auto& [k, n] : isrc) fprintf(f, " %x:%llu", k, n); fprintf(f, "\n"); fclose(f);
}
