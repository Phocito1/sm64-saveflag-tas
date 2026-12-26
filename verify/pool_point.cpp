// Review of N-05: replay one MAP point of scripts/pool/pool2.cpp (same resampling), print every DMA, save the DMEM. Build with -I scripts/pool.
//   pool_point <bases.bin> <base> <sample id hex> <pos> <rate> <out dmem.bin> [search radius in 1/65536 steps]
#include "rsp_pool.hpp"
#include <cstdio>
#include <cstdlib>
#include <unordered_set>
using namespace std;
struct Smp { u32 off, len, id; float tune; };
int main(int c, char** v) {
  FILE* f = fopen(v[1], "rb"); u32 nb; fread(&nb, 4, 1, f); u32 bi = atoi(v[2]); _fseeki64(f, 4 + s64(bi) * (12 + 24 + 0x400000 + 0x2000), SEEK_SET);
  u32 h[3]; char name[24]; fread(h, 4, 3, f); fread(name, 1, 24, f); vector<u8> ram(0x400000), d(4096), im(4096);
  fread(ram.data(), 1, 0x400000, f); fread(d.data(), 1, 4096, f); fread(im.data(), 1, 4096, f); fclose(f);
  vector<Smp> S; vector<s16> W; FILE* g = fopen("C:/data/N64/runs/smp/samples.bin", "rb"); u32 ns, tot; fread(&ns, 4, 1, g); S.resize(ns);
  fread(S.data(), sizeof(Smp), ns, g); fread(&tot, 4, 1, g); W.resize(tot); fread(W.data(), 2, tot, g); fclose(g);
  Rsp b; b.ram = ram.data(); memcpy(b.d, d.data(), 4096); memcpy(b.im, im.data(), 4096); memset(b.r, 0, 128); memset(b.v, 0, sizeof b.v);
  memset(b.acc, 0, sizeof b.acc); for(auto x : {b.cl, b.ch, b.ccl, b.cch, b.ce}) memset(x, 0, 8);
  b.stopImem = false; b.logUndo = false; b.keepReads = false; unordered_set<u32> normal;
  for(u32 i = 0; i < h[1]; i++) { u32 op = ram[h[0] + 8 * i], a = Rsp::rd32(&ram[h[0] + 8 * i + 4]); if(op == 1 || op == 3 || op == 5 || op == 6) normal.insert(a & 0xfffff8); }
  b.stopAtCmd = h[2] + 1; b.run(0, 3000000); b.stopAtCmd = 0; b.log.clear(); b.undo.clear(); b.bad = b.vbad = b.rdp = 0;
  printf("base %s list %x cmds %u big %u natural TEMP", name, h[0], h[1], h[2]); for(int i = 0; i < 16; i++) printf(" %d", s16(b.d[0x5c0 + 2 * i] << 8 | b.d[0x5c1 + 2 * i])); printf("\n");
  { FILE* t = fopen("C:/data/N64/runs/pool_review/natural_dmem.bin", "wb"); fwrite(b.d, 1, 4096, t); fclose(t); }
  u32 id = strtoul(v[3], 0, 16), si = 0; while(S[si].id != id) si++; const Smp& m = S[si]; auto at = [&](s32 k) { return k >= 0 && k < s32(m.len) ? s32(W[m.off + k]) : 0; };
  s16 cf[64][4]; for(int i = 0; i < 64; i++) for(int k = 0; k < 4; k++) cf[i][k] = s16(b.d[0xc0 + 8 * i + 2 * k] << 8 | b.d[0xc1 + 8 * i + 2 * k]);
  auto taps = [&](auto get, u32 n, u32 fr) { s32 o = 0; for(int k = 0; k < 4; k++) o += (get(n + k) * cf[fr * 64 >> 16][k] * 2 + 0x8000) >> 16; return s32(Rsp::csat(o)); };
  double pos0 = atof(v[4]), rate0 = atof(v[5]); int rad = c > 7 ? atoi(v[7]) : 0; int n = 0, hit = 0;
  for(int dp = -rad; dp <= rad; dp++) for(int dr = -rad; dr <= rad; dr++) {
    double pos = pos0 + dp / 65536.0; u32 r2 = u32(rate0 / (0xff60 / 32768.0) * 32768 + 0.5) + dr; u32 p0 = u32(pos), f0 = u32((pos - p0) * 65536); s32 mid[0x160];
    for(u32 j = 0; j < 0x160; j++) { u64 a = f0 + u64(j) * 0xff60 * 2; mid[j] = taps([&](u32 k) { return at(s32(p0 + k)); }, u32(a >> 16), a & 0xffff); }
    Rsp s = b; s.logUndo = true; s.maxUndo = 40000;
    for(u32 j = 0; j < 0xa0; j++) { u64 a = u64(j) * r2 * 2; s.sh(0x5c0 + 2 * j, u16(taps([&](u32 k) { return mid[min<u32>(k, 0x15f)]; }, u32(a >> 16), a & 0xffff))); }
    if(!dp && !dr) { FILE* t = fopen(v[6], "wb"); fwrite(s.d, 1, 4096, t); fclose(t); }
    s.run(0x10c, 1500000); n++; bool h2 = false; for(auto& e : s.log) if(e.write && e.dram >= 0x2076F0 && e.dram <= 0x207718) h2 = true; hit += h2 && s.stop == S_BREAK;
    if((!dp && !dr) || h2) { printf("dp %d dr %d stop %d instr %u reserved %u vbad %u rdp %u:", dp, dr, s.stop, s.instr, s.bad, s.vbad, s.rdp); int k = 0;
      for(auto& e : s.log) if(k++ < 60) printf(" %c%06x<%03x l%x c%u%s", e.write ? 'W' : 'R', e.dram, e.sp, e.length + 8, e.count + 1, e.write && normal.count(e.dram & 0xfffff8) ? "n" : ""); printf("\n"); }
    s.rollback(); }
  printf("points %d with a save hit and BREAK %d\n", n, hit);
}
