// S-18: made by sv_mktrace.py from pool/rsp_pool.hpp, plus a hook before every instruction
// Copy of scripts/imm/rsp_any.hpp for scripts/pool. Added: SP_MEM_ADDR/SP_DRAM_ADDR double buffering as in ares.
// Derived from scripts/smp/rsp_core.hpp. Changes: reserved opcodes do nothing (ares decoder.cpp INVALID), unsupported vector
// operations do nothing and are counted (vbad: result needs a check in ares), SP_SEMAPHORE behaves as in ares io.cpp.
// Fast standalone RSP interpreter for the audio microcode (strategy "sound samples"). Semantics copied from the behaviour of
// ares v148 (ares/n64/rsp/interpreter-*.cpp, dma.cpp). DMA is immediate. Checked against ares by scripts/smp_check.py.
#pragma once
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int8_t s8; typedef int16_t s16; typedef int32_t s32; typedef int64_t s64;

struct Dma { u32 write, dram, sp, length, count, skip, ra, cmd; u8 data[32]; };
struct Undo { u32 a; u8 b[8]; };
enum Stop { S_BREAK = 1, S_LIMIT, S_UNIMP, S_LONG, S_IMEM, S_HALT, S_HIT };

struct Rsp {
  u8 d[4096], im[4096];
  u32 r[32];
  s16 v[32][8];
  s64 acc[8];
  bool cl[8], ch[8], ccl[8], cch[8], ce[8];
  u32 spa = 0, dra = 0, status = 0, sem = 0; // pending registers, what a DMA starts from (ares rsp/dma.cpp: a finished DMA does not change them)
  u32 cspa = 0, cdra = 0;            // current registers, what mfc0 reads
  u8* ram = nullptr;                 // 4 MB, big endian
  bool imemDirty = false, stopLong = false, stopImem = true, logUndo = true, keepReads = true;
  std::vector<Dma> log; std::vector<Undo> undo;
  u32 cmds = 0, instr = 0, stopPc = 0, bad = 0, vbad = 0, rdp = 0;
  s32 stop = 0; u32 stopAtCmd = 0; bool stopEnd = false;
  std::vector<u32>* cmdlog = nullptr;

  static u32 rd32(const u8* p) { return u32(p[0]) << 24 | p[1] << 16 | p[2] << 8 | p[3]; }
  static void wr32(u8* p, u32 x) { p[0] = x >> 24, p[1] = x >> 16, p[2] = x >> 8, p[3] = x; }
  u32 lw(u32 a) const { a &= 0xfff; if(a <= 0xffc) return rd32(d + a); u32 x = 0; for(int i = 0; i < 4; i++) x = x << 8 | d[(a + i) & 0xfff]; return x; }
  u32 lhu(u32 a) const { return d[a & 0xfff] << 8 | d[(a + 1) & 0xfff]; }
  void sw(u32 a, u32 x) { for(int i = 0; i < 4; i++) d[(a + i) & 0xfff] = x >> (24 - 8 * i); }
  void sh(u32 a, u32 x) { d[a & 0xfff] = x >> 8; d[(a + 1) & 0xfff] = x; }
  u8 vb(const s16* x, int i) const { i &= 15; return u16(x[i >> 1]) >> (i & 1 ? 0 : 8); }
  void sb(s16* x, int i, u8 b) { i &= 15; u16 t = x[i >> 1]; x[i >> 1] = i & 1 ? (t & 0xff00) | b : (t & 0xff) | b << 8; }

  void dma(bool w, u32 len) {
    u32 length = len & 0xff8, count = len >> 12 & 0xff, skip = len >> 20 & 0xff8;
    Dma e{w, dra, spa, length, count, skip, r[31], cmds, {}};
    u8* bank = spa & 0x1000 ? im : d;
    if(w) for(int i = 0; i < 32; i++) e.data[i] = bank[(spa + i) & 0xfff];
    if(w || keepReads || count || (spa & 0x1000)) log.push_back(e);
    if(count && stopLong && !w) { stop = S_LONG; return; } if(stopEnd && !w && count == 255) { stop = S_LONG; return; }
    if((spa & 0x1000) && !w) { imemDirty = true; if(stopImem) { stop = S_IMEM; return; } }
    u32 da = dra, sa = spa & 0xff8;
    u32 first = 0; { u32 rowb = length + 8, need = (0x1000 + rowb - 1) / rowb + 1; if(!w && count + 1 > need) { first = count + 1 - need; da = (da + u64(first) * (rowb + skip)) & 0xffffff; sa = (sa + u64(first) * rowb) & 0xff8; } }   // only the last 0x1000 bytes of a read can remain
    for(u32 row = first; row <= count; row++) {
      for(u32 i = 0; i <= length; i += 8) {
        if(w) { if(da < 0x400000) {
          if(logUndo) { Undo u; u.a = da; memcpy(u.b, ram + da, 8); undo.push_back(u); }
          memcpy(ram + da, bank + sa, 8); } }
        else { if(da < 0x400000) memcpy(bank + sa, ram + da, 8); else memset(bank + sa, 0, 8); }
        da = (da + 8) & 0xffffff; sa = (sa + 8) & 0xff8;
      }
      if(row < count) da = (da + skip) & 0xffffff;
    }
    if(maxUndo && undo.size() > maxUndo) { stop = S_HALT; return; }
    cdra = da, cspa = (spa & 0x1000) | sa;
  }
  u32 nextPc = 0;                    // where to go on after a stop at a DMA
  void (*hook)(Rsp&, u32) = nullptr;
  u32 maxUndo = 0;                   // stop (S_HALT = sprays too much) when more than this many 8-byte blocks were written
  void rollback() { for(size_t i = undo.size(); i--;) memcpy(ram + undo[i].a, undo[i].b, 8); undo.clear(); }

  static s16 csat(s64 x) { return x < -32768 ? -32768 : x > 32767 ? 32767 : x; }
  s64 sx(s64 a) const { return s64(u64(a) << 16) >> 16; }
  u16 lowsat(s64 a) const { s16 h = a >> 32, m = a >> 16; if(h < 0) { if(h != -1 || m >= 0) return 0; return a; } if(h != 0 || m < 0) return 0xffff; return a; }

  s32 run(u32 pc, u32 limit) {
    pc &= 0xffc; stop = 0; instr = 0;
    s32 npc = -1;
    while(true) {
      if(instr++ >= limit) { stopPc = pc; return stop = S_LIMIT; }
      if(hook) hook(*this, pc);
      u32 i = rd32(im + pc), here = pc, op = i >> 26, rs = i >> 21 & 31, rt = i >> 16 & 31, rdn = i >> 11 & 31, sa = i >> 6 & 31;
      s32 imm = s16(i); s32 tgt = -1;
      if(here == 0x10c) { cmds++; if(stopAtCmd && cmds == stopAtCmd) { stopPc = here; return stop = S_HIT; } if(cmdlog) { cmdlog->push_back(r[26]); cmdlog->push_back(r[25]); cmdlog->push_back(r[2]); cmdlog->push_back(r[28]); cmdlog->push_back(r[30]); } }
      if(npc >= 0) pc = npc, npc = -1; else pc = (pc + 4) & 0xffc;
      switch(op) {
      case 0: { u32 x = 0; bool wr = true;
        switch(i & 63) {
        case 0: x = r[rt] << sa; break; case 2: x = r[rt] >> sa; break; case 3: x = s32(r[rt]) >> sa; break;
        case 4: x = r[rt] << (r[rs] & 31); break; case 6: x = r[rt] >> (r[rs] & 31); break; case 7: x = s32(r[rt]) >> (r[rs] & 31); break;
        case 8: tgt = r[rs] & 0xffc; wr = false; break;
        case 9: tgt = r[rs] & 0xffc; x = (here + 8) & 0xfff; break;
        case 13: stopPc = here; return stop = S_BREAK;
        case 32: case 33: x = r[rs] + r[rt]; break; case 34: case 35: x = r[rs] - r[rt]; break;
        case 36: x = r[rs] & r[rt]; break; case 37: x = r[rs] | r[rt]; break; case 38: x = r[rs] ^ r[rt]; break; case 39: x = ~(r[rs] | r[rt]); break;
        case 42: x = s32(r[rs]) < s32(r[rt]); break; case 43: x = r[rs] < r[rt]; break;
        default: bad++; wr = false; }
        if(wr) r[rdn] = x; break; }
      case 1: { bool ge = rt & 1; if(rt & 0xe) { bad++; break; }
        bool take = (s32(r[rs]) >= 0) == ge; if(rt & 16) r[31] = (here + 8) & 0xfff; if(take) tgt = (here + 4 + imm * 4) & 0xffc; break; }
      case 2: tgt = i << 2 & 0xffc; break;
      case 3: r[31] = (here + 8) & 0xfff; tgt = i << 2 & 0xffc; break;
      case 4: if(r[rs] == r[rt]) tgt = (here + 4 + imm * 4) & 0xffc; break;
      case 5: if(r[rs] != r[rt]) tgt = (here + 4 + imm * 4) & 0xffc; break;
      case 6: if(s32(r[rs]) <= 0) tgt = (here + 4 + imm * 4) & 0xffc; break;
      case 7: if(s32(r[rs]) > 0) tgt = (here + 4 + imm * 4) & 0xffc; break;
      case 8: case 9: r[rt] = r[rs] + imm; break;
      case 10: r[rt] = s32(r[rs]) < imm; break; case 11: r[rt] = r[rs] < u32(imm); break;
      case 12: r[rt] = r[rs] & u16(imm); break; case 13: r[rt] = r[rs] | u16(imm); break; case 14: r[rt] = r[rs] ^ u16(imm); break;
      case 15: r[rt] = u32(imm) << 16; break;
      case 16: rdn &= 15; if(rs == 0) { u32 x = 0; if(rdn == 0) x = cspa; else if(rdn == 1) x = cdra; else if(rdn == 2 || rdn == 3) x = 0xff8; else if(rdn == 7) { x = sem; sem = 1; } r[rt] = x; }
        else if(rs == 4) { u32 x = r[rt];
          if(rdn == 0) spa = x & 0x1ff8; else if(rdn == 1) dra = x & 0xfffff8;
          else if(rdn == 2 || rdn == 3) { dma(rdn == 3, x); if(stop) { nextPc = pc; stopPc = here; return stop; } }
          else if(rdn == 8 || rdn == 9) rdp++; else if(rdn == 7) sem = 0; else if(rdn == 4) { if((x & 3) == 2) { stopPc = here; return stop = S_HALT; } } }
        else { vbad++; break; } break;
      case 32: r[rt] = s8(d[(r[rs] + imm) & 0xfff]); break;
      case 36: r[rt] = d[(r[rs] + imm) & 0xfff]; break;
      case 33: r[rt] = s16(lhu(r[rs] + imm)); break; case 37: r[rt] = lhu(r[rs] + imm); break;
      case 35: case 39: r[rt] = lw(r[rs] + imm); break;
      case 40: d[(r[rs] + imm) & 0xfff] = r[rt]; break; case 41: sh(r[rs] + imm, r[rt]); break; case 43: sw(r[rs] + imm, r[rt]); break;
      case 50: case 58: { int e = i >> 7 & 15, off = s8(i << 1) >> 1; u32 a = r[rs]; s16* x = v[rt]; bool st = op == 58;
        switch(rdn) {
        case 1: a += off * 2; for(int k = e; k < (st ? e + 2 : std::min(e + 2, 16)); k++, a++) if(st) d[a & 0xfff] = vb(x, k); else sb(x, k, d[a & 0xfff]); break;
        case 2: a += off * 4; for(int k = e; k < (st ? e + 4 : std::min(e + 4, 16)); k++, a++) if(st) d[a & 0xfff] = vb(x, k); else sb(x, k, d[a & 0xfff]); break;
        case 3: a += off * 8; for(int k = e; k < (st ? e + 8 : std::min(e + 8, 16)); k++, a++) if(st) d[a & 0xfff] = vb(x, k); else sb(x, k, d[a & 0xfff]); break;
        case 4: { a += off * 16; int n = 16 + e - (a & 15); if(!st) n = std::min(n, 16); for(int k = e; k < n; k++, a++) if(st) d[a & 0xfff] = vb(x, k); else sb(x, k, d[a & 0xfff]); break; }
        case 5: if(st) { vbad++; break; } a += off * 16; { int k = 16 - (int(a & 15) - e); a &= ~15u; for(; k < 16; k++, a++) sb(x, k, d[a & 0xfff]); } break;
        default: vbad++; } break; }
      case 18: {
        int e = i >> 21 & 15;
        if(!(i & 1 << 25)) { int e2 = i >> 7 & 15; s16* x = v[rdn];
          if(rs == 0) { r[rt] = s16(vb(x, e2) << 8 | vb(x, e2 + 1)); }
          else if(rs == 4) { sb(x, e2, r[rt] >> 8); if(e2 != 15) sb(x, e2 + 1, r[rt]); }
          else { vbad++; break; } break; }
        s16 t[8], s[8]; const s16* vt = v[rt]; memcpy(s, v[rdn], 16);
        if(e < 2) memcpy(t, vt, 16);
        else if(e < 4) for(int k = 0; k < 8; k++) t[k] = vt[(k & ~1) | (e & 1)];
        else if(e < 8) for(int k = 0; k < 8; k++) t[k] = vt[(k & ~3) | (e & 3)];
        else for(int k = 0; k < 8; k++) t[k] = vt[e & 7];
        s16* o = v[sa];
        #define EACH for(int k = 0; k < 8; k++)
        #define U(x) s64(u16(x))
        switch(i & 63) {
        case 0x00: EACH { acc[k] = s64(s[k]) * t[k] * 2 + 0x8000; o[k] = csat(acc[k] >> 16); } break;
        case 0x08: EACH { acc[k] = sx(acc[k] + s64(s[k]) * t[k] * 2); o[k] = csat(acc[k] >> 16); } break;
        case 0x04: EACH { acc[k] = U(s[k]) * U(t[k]) >> 16; o[k] = acc[k]; } break;
        case 0x05: EACH { acc[k] = s64(s[k]) * U(t[k]); o[k] = acc[k] >> 16; } break;
        case 0x06: EACH { acc[k] = U(s[k]) * t[k]; o[k] = acc[k]; } break;
        case 0x07: EACH { acc[k] = s64(s[k]) * t[k] * 65536; o[k] = csat(acc[k] >> 16); } break;
        case 0x0c: EACH { acc[k] = sx(acc[k] + (U(s[k]) * U(t[k]) >> 16)); o[k] = lowsat(acc[k]); } break;
        case 0x0d: EACH { acc[k] = sx(acc[k] + s64(s[k]) * U(t[k])); o[k] = csat(acc[k] >> 16); } break;
        case 0x0e: EACH { acc[k] = sx(acc[k] + U(s[k]) * t[k]); o[k] = lowsat(acc[k]); } break;
        case 0x0f: EACH { acc[k] = sx(acc[k] + s64(s[k]) * t[k] * 65536); o[k] = csat(acc[k] >> 16); } break;
        case 0x10: EACH { s32 x = s[k] + t[k] + cl[k]; acc[k] = (acc[k] & ~0xffffLL) | u16(x); o[k] = csat(x); cl[k] = ch[k] = 0; } break;
        case 0x11: EACH { s32 x = s[k] - t[k] - cl[k]; acc[k] = (acc[k] & ~0xffffLL) | u16(x); o[k] = csat(x); cl[k] = ch[k] = 0; } break;
        case 0x15: EACH { u32 x = u32(u16(s[k])) - u16(t[k]); acc[k] = (acc[k] & ~0xffffLL) | u16(x); cl[k] = x >> 16 & 1; ch[k] = x != 0; o[k] = x; } break;
        case 0x1d: if(e == 8) EACH o[k] = acc[k] >> 32; else if(e == 9) EACH o[k] = acc[k] >> 16; else if(e == 10) EACH o[k] = acc[k]; else EACH o[k] = 0; break;
        case 0x23: EACH { bool g = s[k] > t[k] || (s[k] == t[k] && !(cl[k] && ch[k])); ccl[k] = g; s16 x = g ? s[k] : t[k]; acc[k] = (acc[k] & ~0xffffLL) | u16(x); cch[k] = cl[k] = ch[k] = 0; o[k] = x; } break;
        case 0x24: EACH { u16 a = s[k], b = t[k], x;
            if(cl[k]) { if(!ch[k]) { u16 sum = a + b; bool cy = u32(a) + b != sum; ccl[k] = ce[k] ? (!sum || !cy) : (!sum && !cy); } x = ccl[k] ? u16(-b) : a; }
            else { if(!ch[k]) cch[k] = a >= b; x = cch[k] ? b : a; }
            acc[k] = (acc[k] & ~0xffffLL) | x; o[k] = x; cl[k] = ch[k] = ce[k] = 0; } break;
        case 0x28: EACH { o[k] = s[k] & t[k]; acc[k] = (acc[k] & ~0xffffLL) | u16(o[k]); } break;
        case 0x2c: EACH { o[k] = s[k] ^ t[k]; acc[k] = (acc[k] & ~0xffffLL) | u16(o[k]); } break;
        default: vbad++; }
        break; }
      default: bad++;
      }
      r[0] = 0;
      if(tgt >= 0) npc = tgt;
    }
  }
};
