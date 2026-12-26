// S-10: every write of the first derailed task, for picture x RSP state x list end. Data of the first 32 bytes is kept.
// Aggregated over (address, bytes, rows - 1, data). Skips the audio heap and what it owns (0x1C1000..0x207000), the z-buffer and the framebuffers.
#include "fast_eval.cpp"
#include <unordered_map>
struct Rec { u32 dram, len, count, n, pic, state, end, why, blocks, idx; u8 data[32]; };
static std::unordered_map<u64, Rec> G; static std::mutex gm;
static bool boring(u32 a) { return a >= 0x1C1000 && a < 0x206E00 || a >= 0x38F800; }
API void bs_scan(const int* ids, int n, const u8* fbs, int m, int pic0, const u32* Es, int ne, u32 most, u32 limit, int threads, u64* tally) {
  std::atomic<int> next{0}; std::atomic<u64> ev{0}, br{0}, spray{0}, wr{0};
  auto job = [&] { Work w; w.ram = ram0; Base c; std::unordered_map<u64, Rec> L; u64 e = 0, b0 = 0, sp = 0, nw = 0;
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit); e++; b0 += why == S_BREAK; sp += why == S_HALT; u32 k = 0;
        for(auto& z : w.g.log) if(z.write) { if(z.dram < 0x400000 && !(boring(z.dram) && (!z.count || boring((z.dram + (z.length + 8 + z.skip) * z.count) & 0xffffff)))) { nw++;
            u32 t[3] = {z.dram, z.length, z.count}; u64 h = fnv(fnv(1469598103934665603ull, t, 12), z.data, 32); auto it = L.find(h);
            if(it != L.end()) it->second.n++; else { Rec r{z.dram, z.length + 8, z.count | z.skip << 8, 1, u32(pic0 + j), u32(ids[i]), E, u32(why), u32(w.g.undo.size()), k, {}}; memcpy(r.data, z.data, 32); L.emplace(h, r); } } k++; }
        w.g.rollback(); } }
    ev += e, br += b0, spray += sp, wr += nw; std::lock_guard<std::mutex> l(gm); for(auto& p : L) { auto it = G.find(p.first); if(it != G.end()) it->second.n += p.second.n; else G.insert(p); } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  tally[0] = ev, tally[1] = br, tally[2] = spray, tally[3] = wr;
}
API int bs_size() { return G.size(); }
API void bs_get(Rec* o) { for(auto& p : G) *o++ = p.second; }
// bs_cells: like fe_cells (fast_eval.cpp); a hit is a single-row write that starts at one of `st`. At most `most` blocks. out: 13 words (state, picture, list end, stop, address, 8 data words)
API int bs_cells(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, const u32* st, int ns, u32 most, u32 limit, u32* out, int max, int threads) {
  std::atomic<int> next{0}, hits{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; Base c;
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d; int why = one(w, c, limit);
        if(why != S_HALT) for(auto& z : w.g.log) if(z.write && !z.count && z.length <= 24) for(int s = 0; s < ns; s++) if(z.dram == st[s]) { std::lock_guard<std::mutex> l(mu); int h = hits++;
          if(h < max) { u32* o = out + 13 * h; o[0] = ids[i], o[1] = j, o[2] = E, o[3] = why | (z.length + 8) << 8, o[4] = z.dram; for(int k = 0; k < 8; k++) o[5 + k] = Rsp::rd32(z.data + 4 * k); } }
        w.g.rollback(); } } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  return hits;
}
