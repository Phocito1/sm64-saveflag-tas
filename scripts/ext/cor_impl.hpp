// Bodies of Cor. Included once from host.cpp.
namespace ares::Nintendo64 {
static auto peek(u32 a) -> u32 { return cpu.readDebug<Word>((u64)(s64)(s32)a); }

auto Cor::log(u32 kind, u32 addr, u32 value, u32 reg) -> void {
  if(events.size() < 100000)
    events.push_back({kind, pc, (u32)cpu.ipu.r[31].u32, addr, value, reg, (u32)headless.polls, (u32)cpu.ipu.r[29].u32});
}
auto Cor::relabel() -> void {
  u32 lo = (peek(headL) & 0x3fffff) + 16, hi = peek(headR) & 0x3fffff;
  for(u32 a = lo; a < hi; a += 4) region[a >> 2] = 39999;
}
auto Cor::retag() -> void {   // after a state load: pointers to live slots are taken as fresh, pointers to free slots as stale
  slotGen.assign(objCount, 2); ptrGen.assign(0x100000, 0);
  for(u32 w = 0; w < 0x100000; w++) if(s32 s = slotOf(peek(0x80000000 + w * 4)); s >= 0) ptrGen[w] = peek(objPool + s * objSize + 0x74) >> 16 & 1 ? 2 : 1;
}
auto Cor::step(u32 address, u32 instruction) -> void {
  pc = address;
  if(address == unload && unload && slotGen.size()) if(s32 s = slotOf(cpu.ipu.r[4].u32); s >= 0) slotGen[s]++;
  if(address == allocRa && allocRa) {
    u32 p = cpu.ipu.r[2].u32 & 0x3fffff, id = 0;
    while(id < callsites.size() && callsites[id] != allocRa) id++;
    if(id == callsites.size()) callsites.push_back(allocRa);
    if(p) {
      for(u32 a = p - 16; a < p; a += 4) region[a >> 2] = 39998;
      for(u32 a = p; a < p + allocSize && a < 0x400000; a += 4) region[a >> 2] = 40000 + id;
    }
    allocRa = 0;
  }
  if(address == relabelRa && relabelRa) { relabelRa = 0; relabel(); }
  if(address == poolAlloc) allocRa = cpu.ipu.r[31].u32, allocSize = cpu.ipu.r[4].u32 + 15 & ~15;
  if(address == poolFree || address == poolPop) relabelRa = cpu.ipu.r[31].u32;
  if(instruction >> 26 == 0x11 && (instruction >> 21 & 30) == 0x10) {  // COP1, single or double
    u32 fn = instruction & 63;
    if((fn >= 0x0c && fn <= 0x0f) || fn == 0x24) {
      u32 fs = instruction >> 11 & 31;
      f64 v = instruction >> 21 & 1 ? (f64)cpu.fgr_s<f64>(fs) : (f64)cpu.fgr_s<f32>(fs);
      if(v < 0) v = -v;
      u32 w = pc >> 2 & 0xfffff;
      if(!(v < 32768.0)) {
        if(fmax.size() && !(v <= fmax[w])) fmax[w] = v == v ? (float)v : 3.4e38f;
        if(add(1ull << 58 | w)) if(flag) { f32 s = v; u32 b; memcpy(&b, &s, 4); log('F', instruction, b, 0); }
      }
    }
  }
  u32 low = instruction & 0xfc00003f;
  if(low == 9) {  // jalr
    u32 t = cpu.ipu.r[instruction >> 21 & 31].u32, w = (t & 0x3fffff) >> 2;
    if(t < 0x80000000 || t >= 0x80400000 || t & 3 || !(func[w >> 3] >> (w & 7) & 1))
      if(add(1ull << 63 | (u64)(pc >> 2 & 0xfffff) << 32 | t)) log('J', t, 0, 0);
  }
}
auto Cor::store(u32 vaddr, u32 size, u64 data) -> void {
  stores++;
  u32 where = pc >> 2 & 0xfffff, ra = cpu.ipu.r[31].u32 >> 2 & 0xfffff;
  if((vaddr & 0xdfc00000) != 0x80000000) {
    if((vaddr & 0xffc00000) == 0x80400000 || (vaddr & 0xe0000000) != 0xa0000000)
      if(add(2ull << 62 | (u64)where << 32 | vaddr >> 4)) log('W', vaddr, data, 0);
    return;
  }
  u32 w = (vaddr & 0x3fffff) >> 2;
  u32 r = region[w];
  if(ptrGen.size()) { s32 s = size == 4 ? slotOf((u32)data) : -1; ptrGen[w] = s < 0 ? 0 : slotGen[s]; }
  if(kind[r] == 1) { if(add(5ull << 61 | (u64)where << 32 | w)) log('T', vaddr, data, r); }
  if(kind[r] == 2) {
    u32 slot = (vaddr - objPool) / objSize, obj = objPool + slot * objSize;
    if(!(peek(obj + 0x74) >> 16 & 1)) if(add(6ull << 60 | (u64)where << 20 | ra)) log('S', vaddr, data, r);
  }
  if(watchBits[w >> 3] >> (w & 7) & 1) for(auto& x : watches) if(x.addr == vaddr) {
    s64 v = x.size == 1 ? (s64)(u8)data : x.size == 2 ? (s64)(s16)data : (s64)(s32)data;
    if(v < x.lo) x.lo = v, x.loPoll = headless.polls;
    if(v > x.hi) x.hi = v, x.hiPoll = headless.polls;
    if(watches.size() > 8 && (&x == &watches[6] || &x == &watches[7])) {   // free bytes left in the gfx pool
      (&x == &watches[6] ? gfxHead : gfxEnd) = (u32)data;
      s64 f = (s64)gfxEnd - (s64)gfxHead; auto& y = watches[8];
      if(gfxHead > 0x80207d00 && (gfxHead - 1 - 0x80207d00) / 0xC850 == (gfxEnd - 1 - 0x80207d00) / 0xC850) { if(f < y.lo) y.lo = f, y.loPoll = headless.polls; if(f > y.hi) y.hi = f, y.hiPoll = headless.polls; }
    }
  }
  u64 ctx = (u64)where | (u64)ra << 36;
  if(add(ctx | (u64)r << 20)) {
    bool fresh = add(ctx | 0xffffull << 20);
    if(flag) log(fresh ? 'C' : 'N', vaddr, data, r);
  }
}
auto Cor::load(u32 vaddr, u32 size) -> void {
  loads++;
  if((vaddr & 0xdfc00000) != 0x80000000) {
    if((vaddr & 0xffc00000) == 0x80400000 || (vaddr & 0xe0000000) != 0xa0000000)
      if(add(7ull << 60 | (u64)(pc >> 2 & 0xfffff) << 32 | vaddr >> 4)) log('R', vaddr, 0, 0);
    return;
  }
  u32 w = (vaddr & 0x3fffff) >> 2, r = region[w];
  {
    u64 ctx = 1ull << 57 | (u64)(pc >> 2 & 0xfffff) | (u64)(cpu.ipu.r[31].u32 >> 2 & 0xfffff) << 36;
    if(add(ctx | (u64)r << 20)) { bool fresh = add(ctx | 0xffffull << 20); if(flag && !fresh) log('D', vaddr, peek(vaddr & ~3), r); }
  }
  if(ptrGen.size() && ptrGen[w] && size == 4) if(u32 v = peek(vaddr & ~3); slotOf(v) >= 0 && slotGen[slotOf(v)] != ptrGen[w])
    if(add(11ull << 60 | (u64)(pc >> 2 & 0xfffff) << 16 | r)) log('P', vaddr, v, r);
  if(kind[r] == 2) {
    u32 slot = (vaddr - objPool) / objSize, obj = objPool + slot * objSize;
    if(vaddr - obj != 0x74 && !(peek(obj + 0x74) >> 16 & 1))
      if(add(13ull << 59 | (u64)(pc >> 2 & 0xfffff) << 20 | cpu.ipu.r[31].u32 >> 2 & 0xfffff)) log('L', vaddr, 0, r);
  }
}
auto Cor::exception(u32 code, u32 at) -> void {
  pc = at;
  if(code != 8 && code != 9 && code != 11) if(add(3ull << 62 | (u64)code << 40 | at)) log('X', at, code, 0);
}
}

extern "C" {
#define API2 __declspec(dllexport)
API2 void cor_setup(const u16* region, const u8* kind, const u8* func, u32 objPool, const u32* pool) {
  auto& c = ares::Nintendo64::cor;
  c.region.assign(region, region + 0x100000);
  c.kind.assign(kind, kind + 65536);
  c.func.assign(func, func + 0x20000);
  c.table.assign(1 << 23, 0); c.used = 0; c.fmax.assign(0x100000, 0);
  c.watchBits.assign(0x20000, 0);
  c.objPool = objPool;
  c.poolAlloc = pool[0], c.poolFree = pool[1], c.poolPop = pool[2], c.headL = pool[3], c.headR = pool[4], c.unload = pool[5];
  c.slotGen.assign(240, 2); c.ptrGen.assign(0x100000, 0);
}
API2 void cor_on(int on, int flag) { ares::Nintendo64::cor.on = on; ares::Nintendo64::cor.flag = flag; }
API2 void cor_fmax(float* out) { auto& f = ares::Nintendo64::cor.fmax; memcpy(out, f.data(), f.size() * 4); }
API2 u32 cor_count() { return ares::Nintendo64::cor.events.size(); }
API2 void cor_get(u32* out) { auto& e = ares::Nintendo64::cor.events; memcpy(out, e.data(), e.size() * 32); e.clear(); }
API2 u32 cor_keys(u64* out) { auto& c = ares::Nintendo64::cor; u32 n = 0; for(u64 k : c.table) if(k) { if(out) out[n] = k; n++; } return n; }
API2 void cor_add(const u64* k, u32 n) { for(u32 i = 0; i < n; i++) ares::Nintendo64::cor.add(k[i]); }
API2 void cor_reset(const u64* k, u32 n) { auto& c = ares::Nintendo64::cor; std::fill(c.table.begin(), c.table.end(), 0); c.used = 0; cor_add(k, n); }
API2 u32 cor_sites(u32* out) { auto& c = ares::Nintendo64::cor.callsites; if(out) memcpy(out, c.data(), c.size() * 4); return c.size(); }
API2 void cor_set_sites(const u32* p, u32 n) { ares::Nintendo64::cor.callsites.assign(p, p + n); }
API2 void cor_regions(u16* out) { auto& r = ares::Nintendo64::cor.region; memcpy(out, r.data(), r.size() * 2); }
API2 void cor_set_regions(const u16* in) { auto& r = ares::Nintendo64::cor.region; memcpy(r.data(), in, r.size() * 2); ares::Nintendo64::cor.allocRa = ares::Nintendo64::cor.relabelRa = 0; ares::Nintendo64::cor.retag(); }
API2 void cor_watch(u32 a, u32 size) { auto& c = ares::Nintendo64::cor; c.watches.push_back({a, size, 1ll << 40, -(1ll << 40), 0, 0}); u32 w = (a & 0x3fffff) >> 2; c.watchBits[w >> 3] |= 1 << (w & 7); }
API2 u32 cor_watch_get(s64* out, int reset) { auto& c = ares::Nintendo64::cor; u32 i = 0; for(auto& x : c.watches) { out[i++] = x.lo; out[i++] = x.hi; out[i++] = x.loPoll; out[i++] = x.hiPoll; if(reset) x.lo = 1ll << 40, x.hi = -(1ll << 40); } return i; }
}
