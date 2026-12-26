// S-13: ss_eval2.cpp (S-11) with another last word: the data bytes 4, 12, 20 and 28 of the row (0xFFFFFFFF when the row is shorter than 32), so that the search can see if a block fits before its address does.
// Start 0x32D578: byte 4 = sAudioEnabled (want 0), 12 = gResetTimer (want 0), 20 = gDebugLevelSelect (want not 0).
// Build: clang++ -O3 -march=native -std=c++20 -shared -static -o external/ss_de/de_eval3.dll scripts/de_eval3.cpp
#include "ss_eval2.cpp"
API int de_writes(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 most, u32 limit, u32 lo, u32 hi, u32* out, int max, int threads) {
  std::atomic<int> next{0}, hits{0};
  auto job = [&] { Work w; w.ram = ram0; memset(w.ram.data() + 0x32D560, 0, 0x60); Base c;
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit);
        if(why != S_HALT) for(auto& z : w.g.log) if(z.write && z.dram >= lo && z.dram < hi) { int h = hits++; if(h < max) { u32* o = out + 8 * h; const u8* p = (const u8*)z.data;
          o[0] = ids[i], o[1] = j, o[2] = E, o[3] = z.dram, o[4] = z.length + 8, o[5] = z.count, o[6] = z.skip; o[7] = z.length + 8 < 32 ? 0xFFFFFFFF : u32(p[4]) << 24 | p[12] << 16 | p[20] << 8 | p[28]; } }
        w.g.rollback(); } } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join(); return hits; }
