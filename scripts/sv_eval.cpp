// S-18: offline tools for the first derailed task (from de_eval3.cpp of S-13). Build: scripts/sv_build.py
//  sv_task   everything one task writes outside the audio heap: address, row length, count, skip, stop reason, 32 data bytes
//  sv_sens   which pixels feed the k-th write: each halfword of framebuffer 1 lines lo..hi is replaced in turn; out = address, length, 8 data words per case
//  sv_scan   pictures x states x list ends; hit = after the task sAudioEnabled is 0, gResetTimer is 0 and gDebugLevelSelect is not 0, whatever writes did it. Also counts of the parts.
#include "de_eval3.cpp"
static int setE(Work& w, Base& b, Base& c, u32 E, u32 most) { c.s = b.s; c.s.maxUndo = most; u32 d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d; return 0; }
static bool heap(u32 a) { return a >= 0x1C1000 && a < 0x201000; }
API int sv_task(int id, const u8* fb, u32 E, u32 most, u32 limit, u32* out, int max) {
  static Work w; if(w.ram.empty()) w.ram = ram0; Base& b = *B[id]; memcpy(w.ram.data() + HA, b.heap.data(), HN); memcpy(w.ram.data() + FB, fb, FN); Base c; setE(w, b, c, E, most);
  int why = one(w, c, limit), n = 0;
  for(auto& z : w.g.log) if(z.write && !heap(z.dram) && n < max) { u32* o = out + 13 * n++; o[0] = z.dram, o[1] = z.length + 8, o[2] = z.count, o[3] = z.skip, o[4] = why; for(int k = 0; k < 8; k++) o[5 + k] = Rsp::rd32(z.data + 4 * k); }
  w.g.rollback(); return n;
}
// out: 10 words per case (address, length, 8 data words) of write number k (counted outside the heap); case = pixel index (lo..hi in halfwords of fb) ; val >= 0: set to val, else xor -val
API int sv_sens(int id, const u8* fb, u32 E, u32 most, u32 limit, int k0, int lo, int hi, int val, u32* out, int threads) {
  std::atomic<int> next{lo};
  auto job = [&] { Work w; w.ram = ram0; Base& b = *B[id]; memcpy(w.ram.data() + HA, b.heap.data(), HN); memcpy(w.ram.data() + FB, fb, FN); Base c; u8* p = w.ram.data() + FB;
    for(int q; (q = next++) < hi; ) { u8 o0 = p[2 * q], o1 = p[2 * q + 1]; u32 v = val >= 0 ? val : (o0 << 8 | o1) ^ u32(-val); p[2 * q] = v >> 8; p[2 * q + 1] = v; setE(w, b, c, E, most); one(w, c, limit); u32* o = out + 10 * (q - lo); memset(o, 0, 40); int k = 0;
      for(auto& z : w.g.log) if(z.write && !heap(z.dram) && k++ == k0) { o[0] = z.dram, o[1] = (z.length + 8) | z.count << 16; for(int i = 0; i < 8; i++) o[2 + i] = Rsp::rd32(z.data + 4 * i); }
      w.g.rollback(); p[2 * q] = o0; p[2 * q + 1] = o1; } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join(); return 0;
}
// tally: 0 evals, 1 audio byte written 0, 2 debug byte set, 3 audio 0 and reset 0, 4 hits, 5 audio 0 without other harm, 6 tasks with a single-row 32-byte write anywhere in 0x300000-0x34FFFF, 7 tasks with >= 2 writes outside the heap
// out: 8 + 16 words: state, picture, list end, stop, blocks, blocks elsewhere in code/data (0x246000-0x38F7FF outside 0x32D570-0x32D5A7), first write address, its length | count << 16, 0x32D560..0x32D59F after
API int sv_scan(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 most, u32 limit, int mode, u32* out, int max, int threads, u64* tally) {
  std::atomic<int> next{0}, hits{0}; std::atomic<u64> T[8]; for(auto& x : T) x = 0; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; memset(w.ram.data() + 0x32D560, 0, 0x60); w.ram[0x32D57C] = 1; Base c; u64 t[8] = {};
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN); Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN);
      for(int x = 0; x < ne; x++) { setE(w, b, c, Es[x], most); int why = one(w, c, limit); t[0]++; const u8* p = w.ram.data();
        bool au = !p[0x32D57C], rs = !p[0x32D584], db = p[0x32D58C]; int nw = 0; bool z3 = false; const Dma* first = nullptr;
        for(auto& z : w.g.log) if(z.write && !heap(z.dram)) { nw++; if(!first) first = &z; z3 |= !z.count && z.length == 24 && z.dram >= 0x300000 && z.dram < 0x350000; }
        t[1] += au && why != S_HALT; t[2] += db; t[3] += au && rs; t[6] += z3; t[7] += nw >= 2; bool hit = au && rs && db && why != S_HALT; t[4] += hit;
        if(hit || mode & 1 && au && why != S_HALT || mode & 2 && db && why != S_HALT) { u32 bad = 0; for(auto& u : w.g.undo) bad += u.a >= 0x246000 && u.a < 0x38F800 && (u.a < 0x32D570 || u.a >= 0x32D5A8); if(au && !bad) t[5]++;
          std::lock_guard<std::mutex> l(mu); int h = hits++; if(h < max) { u32* o = out + 24 * h; o[0] = ids[i], o[1] = j, o[2] = Es[x], o[3] = why, o[4] = w.g.undo.size(), o[5] = bad, o[6] = first ? first->dram : 0, o[7] = first ? (first->length + 8) | first->count << 16 : 0; for(int k = 0; k < 16; k++) o[8 + k] = Rsp::rd32(p + 0x32D560 + 4 * k); } }
        w.g.rollback(); } }
    for(int k = 0; k < 8; k++) T[k] += t[k]; };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join(); for(int k = 0; k < 8; k++) tally[k] = T[k]; return hits;
}
// Trace of one task: every instruction address (up to max). For reading what the derail does.
API int sv_pcs(int id, const u8* fb, u32 E, u32 limit, u32* out, int max) {
  static Work w; if(w.ram.empty()) w.ram = ram0; Base& b = *B[id]; memcpy(w.ram.data() + HA, b.heap.data(), HN); memcpy(w.ram.data() + FB, fb, FN); Base c; setE(w, b, c, E, 20000);
  w.g = c.s; w.g.ram = w.ram.data(); std::vector<u32> cl; w.g.cmdlog = &cl; w.g.keepReads = true; w.g.run(b.s.stopPc, limit); int n = 0; for(u32 x : cl) if(n < max) out[n++] = x; w.g.cmdlog = nullptr; w.g.keepReads = false; w.g.rollback(); return n;
}
API void sv_dmem(int id, u8* d, u8* im) { memcpy(d, B[id]->s.d, 4096); memcpy(im, B[id]->s.im, 4096); }
API u32 sv_stop(int id) { return B[id]->s.stopPc; }

// All writes of derailed tasks that start in lo..hi, with the first handler address the picture gives. out: 18 words: state, picture, list end, address, length, count, skip, sp, entry pc, 8 data words, number of the write
API int sv_ev(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 most, u32 limit, u32 lo, u32 hi, u32* out, int max, int threads, u64* tally) {
  std::atomic<int> next{0}, hits{0}; std::atomic<u64> ev{0};
  auto job = [&] { Work w; w.ram = ram0; Base c; u64 e = 0;
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN); Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN);
      for(int x = 0; x < ne; x++) { setE(w, b, c, Es[x], most); u32 R = Es[x] + 0x1fd808; const u8* r = w.ram.data() + R; u32 op = Rsp::rd32(r) >> 23 & 0xfe, en = (r[0xc90 + op] << 8 | r[0xc91 + op]) & 0xffc;
        int why = one(w, c, limit); e++; if(why != S_HALT) { int k = 0; for(auto& z : w.g.log) if(z.write && !heap(z.dram)) { if(z.dram >= lo && z.dram < hi) { int h = hits++; if(h < max) { u32* o = out + 18 * h; o[0] = ids[i], o[1] = j, o[2] = Es[x], o[3] = z.dram, o[4] = z.length + 8, o[5] = z.count, o[6] = z.skip, o[7] = z.sp, o[8] = en; for(int y = 0; y < 8; y++) o[9 + y] = Rsp::rd32(z.data + 4 * y); o[17] = k; } } k++; } }
        w.g.rollback(); } }
    ev += e; };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join(); tally[0] = ev; return hits;
}
