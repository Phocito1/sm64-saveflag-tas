// S-01: like pe_ends in pair_eval2.cpp, but the test is what the task leaves in the save block, not where a write starts.
// fe_ends: every picture x list end (steps of 8) x RSP state. Hit = the four flag bytes at 0x207708 changed (or, with key = 0, any byte of 0x207700..0x20772F).
// key != 0: only hits with (byte 0x20770B & key). Tasks that write more than `most` 8-byte blocks are not hits. out: 17 words (state, picture, list end, stop, blocks written, 12 words from 0x207700)
#include "pair_eval2.cpp"
API int fe_ends(const int* ids, int n, const u8* fbs, int m, u32 elo, u32 ehi, u32 key, u32 most, u32 limit, u32* out, int max, int threads, u64* tally) {
  std::atomic<int> next{0}, hits{0}; std::atomic<u64> ev{0}, ends{0}, chg{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; u64 e = 0, en = 0, ch = 0; Base c; u8 old[0x30]; memcpy(old, w.ram.data() + 0x207700, 0x30);
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(u32 E = elo; E <= ehi; E += 8) { u32 d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit); e++; en += why == S_BREAK; const u8* p = w.ram.data() + 0x207700;
        if(memcmp(p, old, 0x30)) { ch++;
          bool ok = why != S_HALT && (key ? (p[11] & key) && memcmp(p + 8, old + 8, 4) : true);
          if(ok) { std::lock_guard<std::mutex> l(mu); int h = hits++; if(h < max) { u32* o = out + 17 * h; o[0] = ids[i], o[1] = j, o[2] = E, o[3] = why, o[4] = w.g.undo.size(); for(int k = 0; k < 12; k++) o[5 + k] = Rsp::rd32(p + 4 * k); } } }
        w.g.rollback(); } }
    ev += e; ends += en; chg += ch; };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  tally[0] = ev, tally[1] = ends, tally[2] = chg; return hits;
}
API int fe_drop(int id) { delete B[id]; B[id] = nullptr; return 0; }

// Signature of an RSP state: hash of the first two short writes outside the audio heap for every probe picture and list end. States with one signature act alike.
API u64 fe_sig(int id, const u8* fbs, int m, u32 elo, u32 ehi, u32 step, u32 limit) {
  static Work w; if(w.ram.empty()) w.ram = ram0; Base& b = *B[id]; memcpy(w.ram.data() + HA, b.heap.data(), HN); Base c; c.s = b.s; c.s.maxUndo = 64; u64 h = 1469598103934665603ull;
  for(int j = 0; j < m; j++) { memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
    for(u32 E = elo; E <= ehi; E += step) { u32 d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d; int why = one(w, c, limit); (void)why; int k = 0;
      for(auto& q : w.g.log) if(q.write && k < 2) { u32 x[2] = {q.dram, q.length | q.count << 16}; h = fnv(h, x, 8); k++; }
      h = fnv(h, &k, 4); w.g.rollback(); } }
  return h;
}
struct Pod { u8 d[4096], im[4096]; u32 r[32]; s16 v[32][8]; s64 acc[8]; bool cl[8], ch[8], ccl[8], cch[8], ce[8]; u32 spa, dra, status, sem, cspa, cdra, nextPc, stopPc, E; };
API int fe_podsize() { return sizeof(Pod) + HN; }
API void fe_dump(int id, u8* out) { Base& b = *B[id]; Rsp& g = b.s; Pod* p = new Pod; memset(p, 0, sizeof *p);
  #define EACHF(X) X(d) X(im) X(r) X(v) X(acc) X(cl) X(ch) X(ccl) X(cch) X(ce)
  #define ONEF(X) X(spa) X(dra) X(status) X(sem) X(cspa) X(cdra) X(nextPc) X(stopPc)
  #define CP(n) memcpy(p->n, g.n, sizeof g.n);
  #define CO(n) p->n = g.n;
  EACHF(CP) ONEF(CO) p->E = b.E; memcpy(out, p, sizeof *p); memcpy(out + sizeof *p, b.heap.data(), HN); delete p; }
API int fe_load(const u8* in) { Base* b = new Base; Rsp& g = b->s; const Pod* p = (const Pod*)in;
  #define PC(n) memcpy(g.n, p->n, sizeof g.n);
  #define PO(n) g.n = p->n;
  EACHF(PC) ONEF(PO) b->E = p->E; b->h = 0; b->heap.assign(in + sizeof(Pod), in + sizeof(Pod) + HN);
  g.stopImem = false; g.stopEnd = false; g.keepReads = false; g.logUndo = true; g.maxUndo = 20000; B.push_back(b); return B.size() - 1; }

// Like fe_ends, for a list of list ends. Hit = byte 0x20770B gets a bit of `key`, no spray, at most `most` blocks.
API int fe_cells(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 key, u32 most, u32 limit, u32* out, int max, int threads) {
  std::atomic<int> next{0}, hits{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; Base c; u8 old[0x30]; memcpy(old, w.ram.data() + 0x207700, 0x30);
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit); const u8* p = w.ram.data() + 0x207700;
        if(why != S_HALT && (p[11] & key) && memcmp(p + 8, old + 8, 4)) { std::lock_guard<std::mutex> l(mu); int h = hits++;
          if(h < max) { u32* o = out + 17 * h; o[0] = ids[i], o[1] = j, o[2] = E, o[3] = why, o[4] = w.g.undo.size(); for(int k = 0; k < 12; k++) o[5 + k] = Rsp::rd32(p + 4 * k); } }
        w.g.rollback(); } } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  return hits;
}

// fe_cells with a better test for harm: only blocks outside the z-buffer, decompression heap, graphics yield buffer, save buffer and framebuffers count (at most `most`); up to `cap` blocks in all.
static bool harmless(u32 a) { return a >= 0x400 && a < 0x25C00 || a >= 0x1C1000 && a < 0x1CE000 || a >= 0x206E00 && a < 0x207900 || a >= 0x38F800; }
API int fe_cells2(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 key, u32 most, u32 cap, u32 limit, u32* out, int max, int threads) {
  std::atomic<int> next{0}, hits{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; Base c; u8 old[0x30]; memcpy(old, w.ram.data() + 0x207700, 0x30);
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = cap;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit); const u8* p = w.ram.data() + 0x207700;
        if((p[11] & key) && memcmp(p + 8, old + 8, 4)) { u32 bad = 0; for(auto& u : w.g.undo) bad += !harmless(u.a);
          if(bad <= most) { std::lock_guard<std::mutex> l(mu); int h = hits++;
            if(h < max) { u32* o = out + 17 * h; o[0] = ids[i], o[1] = j, o[2] = E, o[3] = why, o[4] = bad << 16 | std::min<size_t>(w.g.undo.size(), 65535); for(int k = 0; k < 12; k++) o[5 + k] = Rsp::rd32(p + 4 * k); } } }
        w.g.rollback(); } } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  return hits;
}
