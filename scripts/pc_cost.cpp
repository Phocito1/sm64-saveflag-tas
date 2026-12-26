// S-20 (track COPY): how many colour steps is a picture away from a useful program copy? Build: python scripts/pc_build.py pc_cost
// Uses pc_scan.cpp for the plain event. Classes: target address, allowed length halfwords, allowed sources (tables made in Python: cost in colour steps for all 65536 halfword values).
#include "pc_scan.cpp"
#include <cstdlib>
#include <algorithm>
struct Cls { u32 T; const u8* cl; const u8* cs; };     // cl[L halfword], cs[source halfword] = colour steps, 0 = good; cs 255 = never; sources outside the program (bit 12 clear) are checked by dm
static const u8* IMG; static u8 HC[65536]; static bool ready = false;
static int hcost(u32 v) { int R = v >> 11, G = v >> 6 & 31, B = v >> 1 & 31; return (R & 1) + abs(G - 9) + (B < 8 ? 8 - B : B > 11 ? B - 11 : 0); }
static inline int lowcost(int d, int& rest) {          // d = wanted (multiple of 8) minus sum, low 16 bits; reach a value in [0,7] with steps of 0x800, 0x40 and 2
  int best = 999; for(int a = (d >= 0 ? d / 0x800 : -((-d) / 0x800)) - 1, k = 0; k < 3; k++, a++) { int r = d - a * 0x800; for(int b = (r >= 0 ? r / 0x40 : -((-r) / 0x40)) - 1, q = 0; q < 3; q++, b++) { int s = r - b * 0x40;
      // new sum = sum + steps, so wanted - new = s - 2c must lie in (-8, 0]: the sum may be up to 7 above the target
      int c = s > 0 ? (s + 1) / 2 : s <= -8 ? -((-s - 8) / 2 + 1) : 0; int w = abs(a) + abs(b) + abs(c); best = std::min(best, w); } } return best; }
static inline int hicost(int d) { d = ((d % 256) + 256) % 256; int best = 999; for(int b = -2; b <= 2; b++) { int s = (((d - b * 0x40) % 256) + 256) % 256; if(s > 128) s -= 256; int w = abs(b) + (abs(s) + 1) / 2; best = std::min(best, w); } return best; }
static inline int tcost(u32 S, u32 T) {
  int best = 999; int lo = int(T & 0xFFFF) - int(S & 0xFFFF);
  for(int k = -1; k <= 1; k++) { int d = lo + k * 0x10000, h = int(T >> 16) - int(S >> 16 & 0xFF) - k; int x; if(abs(d) > 0xC000) continue; best = std::min(best, lowcost(d, x) + hicost(h)); } return best; }
static bool dmok(const u8* r, u32 src, u32 T) {        // source in data memory = picture bytes: reset timer byte 0 or above 127, debug byte not 0
  auto b = [&](u32 a) { return r[at((src & 0xFF8) + a - T & 0xFFF)]; }; u8 rs = T <= 0x32D584 ? b(0x32D584) : 0, db = b(0x32D58C), au = T <= 0x32D57C ? b(0x32D57C) : 0; return db && (rs == 0 || rs > 127) && !au; }
// out per hit: picture, E, class, cost, handler cost, target cost, length cost, source cost, w0, w1, T now, src, L, handler
API int pc_near(const u8* s, int m, u32 row0, u32 n, const u32* Es, int ne, const u32* Ts, const u8* cls_l, const u8* cls_s, int nc, int maxcost, u32* out, int max) {
  if(!ready) { for(u32 v = 0; v < 65536; v++) HC[v] = std::min(255, hcost(v)); ready = true; } int hits = 0;
  for(int j = 0; j < m; j++) for(int x = 0; x < ne; x++) { u32 E = Es[x], o = E + 0x1FD808 - 0x3B5000 - 640 * row0; if(o + 4096 > n) continue; const u8* r = s + size_t(j) * n + o;
      u32 w0 = b32(r), h = b16(r + 0xC90 + (w0 >> 23 & 0xFE)); int c0 = HC[h]; if(c0 > maxcost) continue; u32 L = b16(r + at(0x364)), src = b16(r + at(0x362)), w1 = b32(r + 4), S = (b32(r + at(0x320 + ((w1 >> 24) << 2))) + (w1 & 0xFFFFFF)) & 0xFFFFFF;
      int bc = 999, bk = 0, b1 = 0, b2 = 0, b3 = 0; for(int k = 0; k < nc; k++) { int c2 = cls_l[size_t(k) * 65536 + L]; if(c0 + c2 > maxcost) continue; int c3 = src & 0x1000 ? cls_s[size_t(k) * 65536 + src] : dmok(r, src, Ts[k]) ? 0 : cls_s[size_t(k) * 65536 + src]; if(c0 + c2 + c3 > maxcost) continue;
        int c1 = tcost(S, Ts[k]); int c = c0 + c1 + c2 + c3; if(c < bc) bc = c, bk = k, b1 = c1, b2 = c2, b3 = c3; }
      if(bc <= maxcost) { if(hits < max) { u32* q = out + 14 * hits; q[0] = j, q[1] = E, q[2] = bk, q[3] = bc, q[4] = c0, q[5] = b1, q[6] = b2, q[7] = b3, q[8] = w0, q[9] = w1, q[10] = S, q[11] = src, q[12] = L, q[13] = h; } hits++; } }
  return hits; }
