// Offline enumeration for the sound sample study: rebuild one note's part of a captured audio list with other sounds, positions,
// pitches, volumes, pan indexes, chunk slots and classes, run the real microcode on it, and look at every RSP write.
// RESEARCH ONLY: nothing here is an input-reachability claim.
//   smp_enum <base.bin> <samples.bin> <seed> <inner> <seconds> <classes> <idx lo> <idx hi> <out.txt> [natural]
#include "rsp_core.hpp"
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <string>
#include <unordered_set>
#include <map>
#include <unordered_map>
#include <set>
#include <array>
using namespace std;
struct Rng { u64 s; u32 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (s * 0x2545F4914F6CDD1DULL) >> 32; } u32 n(u32 k) { return u64(next()) * k >> 32; } double f() { return next() / 4294967296.0; } };
struct Cmd { u32 a, b; };
struct Base { u32 list, n, fr, gs, env, ge, L, envA, panBuf; vector<u8> ram, d, im; vector<Cmd> l; };
struct Smp { u32 off, len, id; float tune; };
static u16 PL[129], PR[129];
static vector<Cmd> panGroup(int cls, u32 P, u32 g, u32 L, u32 buf) {   // cls 0 init, 1 run, 2 hold, 3 release (new pan shift g)
  u32 st = buf - 0x20; vector<Cmd> o; u32 pan = cls >= 3 ? g : P, prev = cls >= 2 ? P : 0; u32 c = (pan + L - prev) & 0xffff;
  if(cls == 0) { o = {{0x0a000200, L}, {0x0a000000, ((0x200 + pan) & 0xffff) << 16 | L}, {0x02000200, pan}}; }
  else {
    if(prev == 0) {
      o = {{0x0a000200, 8}, {0x02000008, 8}, {0x0a000200, 0x100010}, {0x08000000, 32}, {0x06000000, st}};
      u32 pitch = (L << 15) / (pan + L + 8); o.push_back({0x08000208, c}); o.push_back({0x05000000 | (pitch & 0xffff), st});
    } else {
      s32 den = pan == 0 ? s32(L) - s32(prev) - 4 : s32(L + pan) - s32(prev); u32 pitch = den ? u32(s32(L << 15) / den) & 0xffff : 0;
      o.push_back({0x08000200, c}); o.push_back({0x05000000 | pitch, st});
      o.push_back({0x08000200, prev}); o.push_back({0x04000000, buf});
    }
    o.push_back({0x0a000000, ((0x200 + prev) & 0xffff) << 16 | c});
  }
  if(pan) { o.push_back({0x08000000, (0x200 + L) << 16 | pan}); o.push_back({0x06000000, buf}); }
  return o;
}
static double ramp(u32 s, u32 t, u32 n) { double a = (t >> 8) ? (t >> 8) : 1.0 / 256, b = (s >> 8) ? (s >> 8) : 1.0 / 256; return pow(a / b, 8.0 / n) * 65536; }
int main(int c, char** v) {
  FILE* f = fopen(v[1], "rb"); u32 nb; fread(&nb, 4, 1, f); vector<Base> B(nb);
  for(auto& b : B) { u32 h[9]; fread(h, 4, 9, f); b.list = h[0], b.n = h[1], b.fr = h[2], b.gs = h[3], b.env = h[4], b.ge = h[5], b.L = h[6], b.envA = h[7], b.panBuf = h[8];
    b.ram.resize(0x400000); b.d.resize(4096); b.im.resize(4096); fread(b.ram.data(), 1, 0x400000, f); fread(b.d.data(), 1, 4096, f); fread(b.im.data(), 1, 4096, f);
    for(u32 i = 0; i < b.n; i++) b.l.push_back({Rsp::rd32(&b.ram[b.list + 8 * i]), Rsp::rd32(&b.ram[b.list + 8 * i + 4])}); }
  fclose(f);
  f = fopen(v[2], "rb"); u32 ns; fread(&ns, 4, 1, f); vector<Smp> S(ns); fread(S.data(), sizeof(Smp), ns, f); u32 tot; fread(&tot, 4, 1, f); vector<s16> W(tot); fread(W.data(), 2, tot, f);
  fread(PL, 2, 129, f); fread(PR, 2, 129, f); fclose(f);
  Rng R{u64(atoll(v[3])) * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL}; u32 inner = atoi(v[4]); double secs = atof(v[5]); string classes = v[6]; int lo = atoi(v[7]), hi = atoi(v[8]);
  for(u32 i = 0; i < nb; i++) { auto& b = B[i]; bool ok = false; int mc = -1; u32 mp = 0; for(int x = 1; x < 129 && !ok; x++) for(int cl = 0; cl < 5 && !ok; cl++) for(u32 y = 0; y <= (cl == 3 ? 4u : cl == 4 ? 128u : 0u) && !ok; y++) { u32 g = cl == 4 ? (PR[y] ? PR[y] : PL[y]) : y * 16; u32 P = PR[x] ? PR[x] : PL[x]; auto o = panGroup(cl, P, g, b.L, b.panBuf); o.push_back({0x08000000, b.L}); if(o.size() != b.ge - b.env - 1) continue; ok = true; for(u32 j = 0; j < o.size(); j++) if(o[j].a != b.l[b.env + 1 + j].a || o[j].b != b.l[b.env + 1 + j].b) ok = false; if(ok) mc = cl, mp = x; } printf("base %u list %x n %u group %u-%u rebuilt exactly: %s class %d index -%u\n", i, b.list, b.n, b.gs, b.ge, ok ? "yes" : "NO", mc, mp); }
  FILE* out = fopen(v[9], "w"); int part = -1, parts = 1, xslot = 0; bool done = false; if(c > 10) sscanf(v[10], "%d/%d/%d", &part, &parts, &xslot); if(part >= 0) { inner = 0x7fffffff; }
  struct St { u64 runs = 0, strayRuns = 0, stray = 0, low = 0, near_ = 0, win = 0, pay = 0, zero = 0, imem = 0, end = 0, brk = 0, bad = 0, zeroData = 0, many = 0; }; map<int, St> T; u64 page[64] = {}, ipage[65] = {}, dataLow[4] = {};
  auto t0 = clock(); vector<u8> ram; Rsp s, snap; s.keepReads = false; s.stopImem = false; double weights = 0; u64 instrs = 0, sur = 0, surLow = 0, hist4[1024] = {}, first0 = 0; unordered_map<u32, u32> addrs; struct { u64 runs, multi, pairs, data, win, nearw; } cl = {}; unordered_map<u32, u32> clA; u64 cl4[1024] = {}; map<int, array<u64, 2>> perIdx; vector<int> special = {12,16,18,32,36,38,52,56,58,72,76,78,92,96,112,116}; for(auto& x : S) weights += x.len;
  vector<double> cum; { double a = 0; for(auto& x : S) cum.push_back(a += x.len); }
  while(double(clock() - t0) / CLOCKS_PER_SEC < secs && !done) {
    Base& b = B[part >= 0 ? 2 : R.n(nb)]; int cls = classes[R.n(classes.size())] - '0'; int idx = lo + int(R.n(hi - lo + 1)); if(cls == 0) idx = special[R.n(special.size())]; if(idx < lo || idx > hi) continue; u32 k = part >= 0 ? xslot : R.n(40);
    bool right = PR[idx] != 0; u32 P = right ? PR[idx] : PL[idx]; u32 g = part >= 0 || R.n(2) ? 0 : R.n(5) * 16; u32 xi = 0, xp = 0; for(int j = 0; j < part; j++) { if(++xp >= S[xi].len) xi++, xp = 0; } u32 L = b.L; if(cls == 4) { u32 x = 1 + R.n(128); g = PR[x] ? PR[x] : PL[x]; }
    // list: k no-ops, the prefix, the rebuilt note, then the rest with its own pan groups rebuilt for the same pan
    vector<Cmd> l(k, Cmd{0, 0}); u32 q = b.list; for(u32 i = 0; i < b.gs; i++) l.push_back(b.l[i]);
    u32 fr = k + b.fr, gs = l.size(), res = right ? 0x200 : 0x4c0, res2 = right ? 0x600 : 0x200;
    l.push_back({0x02000200, 0x140}); l.push_back({0x08000000, res << 16 | L}); l.push_back({0x08080000 | res2, 0x07400880});
    u32 sv = l.size(); for(int i = 0; i < 4; i++) l.push_back({0, 0}); l.push_back({0x09087fff, 0x4c00}); l.push_back({0x03090000, b.envA});
    for(auto x : panGroup(cls, P, g, L, b.panBuf)) l.push_back(x);
    l.push_back({0x08000000, L}); l.push_back({0x0c007fff, 0x02000000u | (right ? 0x4c0u : 0x600u)});
    for(u32 i = b.ge + 1; i < b.n; i++) {
      Cmd x = b.l[i]; l.push_back(x);
      if(x.a == 0x03080000 || x.a == 0x03090000) { u32 e = i + 1; while(e < b.n && !(b.l[e].a == 0x0c007fff && (b.l[e].b >> 16) == 0x200)) if(b.l[e].a >> 24 == 3 || b.l[e].a >> 24 == 11) { e = b.n; } else e++;
        if(e < b.n) { bool had = false; u32 pb = 0; for(u32 j = i + 1; j < e; j++) { if((b.l[j].b & 0xffff) >= 0x600 && (b.l[j].a >> 24 == 8 || b.l[j].a >> 24 == 2)) had = true; if(b.l[j].a >> 24 == 6) pb = b.l[j].b; }
          if(had && pb) { if(cls != 3) for(auto y : panGroup(2, cls == 4 ? g : P, 0, L, pb)) l.push_back(y); else if(g) for(auto y : panGroup(2, g, 0, L, pb)) l.push_back(y);
            if(cls != 3 || g) l.push_back({0x08000000, L}), l.push_back({0x0c007fff, 0x02000000u | (right ? 0x4c0u : 0x600u)}); i = e; } } }
    }
    ram = b.ram; for(u32 i = 0; i < l.size() + 8; i++) { Cmd x = i < l.size() ? l[i] : Cmd{0, 0}; Rsp::wr32(&ram[q + 8 * i], x.a); Rsp::wr32(&ram[q + 8 * i + 4], x.b); }
    unordered_set<u32> normal; for(auto& x : l) { u32 op = x.a >> 24; if(op == 1 || op == 3 || op == 5 || op == 6) normal.insert(x.b & 0xfffff8); }
    s.ram = ram.data(); memcpy(s.d, b.d.data(), 4096); memcpy(s.im, b.im.data(), 4096); Rsp::wr32(s.d + 0xff4, l.size() * 8); memset(s.r, 0, 128); memset(s.v, 0, sizeof s.v); memset(s.acc, 0, sizeof s.acc); memset(s.cl, 0, 8); memset(s.ch, 0, 8); memset(s.ccl, 0, 8); memset(s.cch, 0, 8); memset(s.ce, 0, 8);
    s.spa = s.dra = 0; s.logUndo = false; s.log.clear(); s.undo.clear(); s.cmds = 0; s.stopAtCmd = fr + 1; s.run(0, 3000000); s.stopAtCmd = 0;
    if(s.stop != S_HIT) { fprintf(stderr, "prefix stop %d pc %x cmds %d want %d\n", s.stop, s.stopPc, s.cmds, fr); return 1; }
    snap = s; u32 resumePc = 0x10c; s.logUndo = true; u32 chunkD = s.r[29], chunkA = s.r[28], chunkN = s.r[30]; St& t = T[cls * 1000 + idx];
    for(u32 it = 0; it < inner; it++) {
      { s.undo.clear(); s.log.clear(); memcpy(s.d, snap.d, 4096); if(s.imemDirty) memcpy(s.im, snap.im, 4096), s.imemDirty = false; memcpy(s.r, snap.r, 128); memcpy(s.v, snap.v, sizeof s.v); memcpy(s.acc, snap.acc, sizeof s.acc); s.spa = snap.spa, s.dra = snap.dra; s.cmds = 0; }
      double u = R.f() * weights; u32 si = lower_bound(cum.begin(), cum.end(), u) - cum.begin(); if(cls == 0) si = R.n(ns); const Smp& m0 = S[min(si, ns - 1)];
      u32 p = cls == 0 ? 0 : R.n(m0.len); const s16* w = &W[m0.off]; const Smp* cur = &m0; auto at = [&](s32 i) -> s16 { return i < 0 || i >= s32(cur->len) ? 0 : w[i]; };
      if(part >= 0) { if(xi >= ns) { done = true; break; } } const Smp& m = part >= 0 ? S[xi] : m0; if(part >= 0) { p = xp; w = &W[m.off]; cur = &m; xp += parts; while(xi < ns && xp >= S[xi].len) xp -= S[xi].len, xi++; }
      u32 pitch; double fq = cls == 0 && R.n(2) ? m.tune * (1 + R.f()) : pow(2, R.f() * 4 - 2); if(part >= 0) fq = 4; bool two = fq >= 2; if(fq >= 3.99993) fq = 3.99993; if(two) fq /= 2; pitch = u32(fq * 32768) & 0xffff;
      u8* D = s.d; u32 in;
      if(!two) { u32 fr0 = p & 15 ? p & ~15u : (p ? p - 16 : 0); in = 0x180 + 2 * (p - fr0); if(cls == 0) in = 0x180; u32 cnt = (u32(fq * L / 2) + (p - fr0) + 31) & ~15u; for(u32 j = 0; j < cnt; j++) s.sh(0x740 + 2 * j, at(fr0 + j)); }
      else { in = 0x24; for(u32 j = 0; j < 0x9c; j++) { u32 a = j * 0xff60 * 2, n = a >> 16, f = ((a & 0xffff) * 64 >> 16) * 8 + 0xc0; s32 o = 0; for(u32 h = 0; h < 4; h++) { s32 x = n + h < 4 ? 0 : at(p + n + h - 4); s32 cf = s16(b.d[0] * 0 + (s.d[f + 2 * h] << 8 | s.d[f + 2 * h + 1])); o += (x * cf * 2 + 0x8000) >> 16; } s.sh(0x5e0 + 2 * j, u32(Rsp::csat(o))); } for(u32 j = 0; j < 0x40; j++) s.sh(0x720 + 2 * j, at(p + 0x100 + j)); }
      s.sh(0x360, in + 0x5c0); s.r[26] = (cls == 0 ? 0x05010000 : 0x05000000) | pitch;
      u32 sa = s.r[25]; s16 keep[16]; memcpy(keep, &ram[sa], 32); for(int j = 0; j < 4; j++) { s16 x = at(p - 4 + j); ram[sa + 2 * j] = x >> 8; ram[sa + 2 * j + 1] = x; } ram[sa + 8] = R.next(); ram[sa + 9] = R.next(); for(int j = 10; j < 32; j++) ram[sa + j] = 0;
      static const u16 TV[] = {1, 0x100, 0x200, 0x300, 0x400, 0x500, 0x600, 0x700, 0x800, 0xa00, 0xc00, 0x1000, 0x1600, 0x1e00, 0x2800, 0x4000};
      u16 tl = TV[R.n(16)], tr = TV[R.n(16)], sl = 1, sr = 1; if(cls) { sl = TV[R.n(16)], sr = TV[R.n(16)]; if(R.n(2)) sl = sr = 0x7000 >> R.n(4) & 0x7f00; }
      u32 rl = u32(ramp(sl, tl, L / 2)), rr = u32(ramp(sr, tr, L / 2)); Cmd vc[4] = {{0x09060000u | sl, 0}, {0x09040000u | sr, 0}, {0x09020000u | tl, rl}, {0x09000000u | tr, rr}};
      for(int j = 0; j < 4; j++) { u32 a = q + 8 * (sv + j); Rsp::wr32(&ram[a], vc[j].a), Rsp::wr32(&ram[a + 4], vc[j].b); u32 o = a - chunkA; if(o < chunkN) Rsp::wr32(D + chunkD + o, vc[j].a), Rsp::wr32(D + chunkD + o + 4, vc[j].b); }
      s.stopEnd = true; s.maxLog = 700; s.run(resumePc, 250000); instrs += s.instr;
      t.runs++; int why = s.stop; if(why == S_LONG) t.end++; else if(why == S_BREAK) t.brk++; else t.bad++;
      auto say = [&](const char* tag) { fprintf(out, "%s cls %d idx -%d P %04x slot %u base %u sample %u pos %u pitch %04x two %d vol %x>%x %x>%x stop %d |", tag, cls, idx, P, k, u32(&b - &B[0]), m.id, p, pitch, two, sl, tl, sr, tr, why); for(auto& e : s.log) if(e.write && !normal.count(e.dram)) { fprintf(out, " W%06x<%03x l%x c%u s%x ", e.dram, e.sp, e.length + 8, e.count, e.skip); for(int j = 0; j < 32; j++) fprintf(out, "%02x", e.data[j]); } fprintf(out, "\n"); fflush(out); };
      map<u32, const Dma*> dm; u64 bytes = 0; set<u32> da; u32 n = 0; bool winhit = false, z = false;
      for(auto& e : s.log) {
        if(!e.write) { if(e.sp & 0x1000) { t.imem++; ipage[min<u32>(e.dram >> 16, 64)]++; } continue; }
        if(normal.count(e.dram) || e.cmd < gs - fr) continue;
        n++; t.stray++; if(e.dram >= 0x400000) continue; t.low++; page[e.dram >> 16]++; dm[e.dram] = &e; bytes += u64(e.count + 1) * (e.length + 8); da.insert(e.dram); if((e.dram >> 16) == 0x33) t.near_++;
        bool zd = true; for(int j = 0; j < 32; j++) if(e.data[j]) zd = false; if(zd) t.zeroData++;
        for(u32 r = 0; r <= e.count; r++) { u32 a = e.dram + r * (e.length + 8 + e.skip); if(a < 0x33b258 && a + e.length + 8 > 0x33b250 && a >= 0x33b238) winhit = true; if(a < 0x24b000 && a + e.length + 8 > 0x24ae00) z = true; }
        // data statistic: an aligned 8-byte block xxxx 0017/0015 tttt(>0) in the first 0x20 bytes, wherever it was written
        for(int j = 0; j < 32; j += 8) { u32 h = e.data[j + 2] << 8 | e.data[j + 3], tt = e.data[j + 4] << 8 | e.data[j + 5]; bool pre = true; for(int x = 0; x < j; x++) if(e.data[x]) pre = false; if((h == 0x17 || h == 0x15) && tt && tt < 0x8000) { dataLow[0]++; if(pre) dataLow[1]++; } }
      }
      if((why == S_LONG || why == S_BREAK) && !da.empty() && bytes <= 0x1000 && s.log.size() < 700) { cl.runs++; if(dm.size() > 4) cl.multi++; for(auto& [a, e] : dm) { cl.pairs++; clA[a]++; cl4[a >> 12]++; int kind = 0; for(int j = 0; j < 32; j += 8) { u32 h = e->data[j + 2] << 8 | e->data[j + 3], tt = e->data[j + 4] << 8 | e->data[j + 5]; bool pre = true; for(int x = 0; x < j; x++) if(e->data[x]) pre = false; if(pre && (h == 0x17 || h == 0x15) && tt && tt < 0x8000) kind = 1; } cl.data += kind; if(!da.count(0) && a < 0x33b258 && a >= 0x33b238) { cl.win++; say("CLEANWIN"); } if(a >= 0x24aec0 && a < 0x24af00) say("CLEANZ"); if(a >= 0x33b000 && a < 0x33b800) cl.nearw++; } perIdx[cls * 1000 + idx][0]++; perIdx[cls * 1000 + idx][1] += dm.size(); } for(u32 a : da) { addrs[a]++; hist4[a >> 12]++; } if(n && (why == S_LONG || why == S_BREAK)) { sur++; if(!da.empty()) surLow++; } if(n) t.strayRuns++; if(n > 4) t.many++;
      if(winhit) { t.win++; u32 h = ram[0x33b252] << 8 | ram[0x33b253]; s32 tt = s16(ram[0x33b254] << 8 | ram[0x33b255]); bool pre = !memcmp(&ram[0x33b238], &b.ram[0x33b238], 0x18) || all_of(&ram[0x33b238], &ram[0x33b250], [](u8 x) { return !x; }); if((h == 0x17 || h == 0x15) && tt > 0) { t.pay++; say(pre ? "PAYLOAD" : "PAYLOAD-dirty"); } else if(t.win < 20) say("window"); }
      if(z) { bool ok = true; for(u32 a = 0x24aee8; a < 0x24afd8; a++) if(ram[a]) ok = false; if(ok) { t.zero++; say("ZERO"); } }
      s.rollback(); memcpy(&ram[sa], keep, 32);
    }
  }
  fprintf(out, "seconds %.0f\ncls idx P runs | runs with stray, stray writes, below 4MB, page 0x33, window, payload, zero | all-zero data, >4 strays, IMEM loads | list end, BREAK, other\n", double(clock() - t0) / CLOCKS_PER_SEC);
  St A; for(auto& [key, t] : T) { fprintf(out, "ROW %d -%d %04x %llu | %llu %llu %llu %llu %llu %llu %llu | %llu %llu %llu | %llu %llu %llu\n", key / 1000, key % 1000, PR[key % 1000] ? PR[key % 1000] : PL[key % 1000], t.runs, t.strayRuns, t.stray, t.low, t.near_, t.win, t.pay, t.zero, t.zeroData, t.many, t.imem, t.end, t.brk, t.bad);
    A.runs += t.runs, A.strayRuns += t.strayRuns, A.stray += t.stray, A.low += t.low, A.near_ += t.near_, A.win += t.win, A.pay += t.pay, A.zero += t.zero, A.zeroData += t.zeroData, A.imem += t.imem, A.end += t.end, A.brk += t.brk, A.bad += t.bad; }
  fprintf(out, "TOTAL runs %llu strayRuns %llu stray %llu low %llu page33 %llu window %llu payload %llu zero %llu zeroData %llu imem %llu end %llu break %llu other %llu\n", A.runs, A.strayRuns, A.stray, A.low, A.near_, A.win, A.pay, A.zero, A.zeroData, A.imem, A.end, A.brk, A.bad);
  { vector<pair<u32, u32>> top; for(auto& x : addrs) top.push_back({x.second, x.first}); sort(top.rbegin(), top.rend()); u64 all = 0; for(auto& x : top) all += x.first; u64 single = 0; for(auto& x : top) single += x.first == 1; fprintf(out, "runs with strays that end at the list end or BREAK %llu, of them below 4MB %llu\n(run, address) pairs below 4MB %llu distinct addresses %zu seen once %llu\ntop", sur, surLow, all, addrs.size(), single); for(size_t i = 0; i < min<size_t>(12, top.size()); i++) fprintf(out, " %06x:%u", top[i].second, top[i].first); fprintf(out, "\npairs per 4 KB around 0x33b250:"); for(int i = 0x330; i < 0x346; i++) fprintf(out, " %llu", hist4[i]); fprintf(out, "\npairs per 4 KB around 0x24aee8:"); for(int i = 0x242; i < 0x254; i++) fprintf(out, " %llu", hist4[i]); u64 s3 = 0, s8 = 0; for(int i = 0x300; i < 0x380; i++) s3 += hist4[i]; for(int i = 0x100; i < 0x400; i++) s8 += hist4[i]; fprintf(out, "\npairs in 0x300000-0x37ffff %llu, in 0x100000-0x3fffff %llu\n", s3, s8); }
  { u64 one = 0, r3 = 0, r1 = 0, d1 = 0, hx = 0; for(auto& x : clA) { one += x.second == 1; if(x.first >= 0x100000) d1++; if(x.first >= 0x300000 && x.first < 0x380000) hx++; } for(int i = 0x300; i < 0x380; i++) r3 += cl4[i]; for(int i = 0x100; i < 0x400; i++) r1 += cl4[i]; fprintf(out, "CLEAN runs %llu with more than 4 addresses %llu (run, address) pairs %llu distinct %zu seen once %llu; at 0x100000 up %llu pairs %llu distinct; 0x300000-0x37ffff %llu pairs %llu distinct; 0x33b000-0x33b7ff %llu; window %llu; payload-like data %llu\n", cl.runs, cl.multi, cl.pairs, clA.size(), one, r1, d1, r3, hx, cl.nearw, cl.win, cl.data); for(auto& [k, a] : perIdx) fprintf(out, "CL %d -%d %llu %llu\n", k / 1000, k % 1000, a[0], a[1]); fprintf(out, "clean pairs per 64 KB"); for(int i = 0; i < 64; i++) { u64 x = 0; for(int j = 0; j < 16; j++) x += cl4[i * 16 + j]; fprintf(out, " %02x:%llu", i, x); } fprintf(out, "\n"); }
  fprintf(out, "instructions per run %.0f\n", double(instrs) / max<u64>(1, A.runs)); fprintf(out, "data blocks: any 8-aligned op15/17 block %llu, with zeros before it %llu\npages", dataLow[0], dataLow[1]); for(int i = 0; i < 64; i++) fprintf(out, " %02x:%llu", i, page[i]); fprintf(out, "\nIMEM source pages"); for(int i = 0; i < 65; i++) if(ipage[i]) fprintf(out, " %02x:%llu", i, ipage[i]); fprintf(out, "\n"); fclose(out);
}
