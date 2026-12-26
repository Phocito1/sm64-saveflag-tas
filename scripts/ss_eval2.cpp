// S-11: ss_eval.cpp plus a list of all writes of derailed tasks that start in a given address range (any shape). For the guided search: first a picture whose write lands near the target, then small camera changes.
// Build: clang++ -O3 -march=native -std=c++20 -shared -static -o external/ss/ss_eval2.dll scripts/ss_eval2.cpp
#include "ss_eval.cpp"
// out: 8 words per write: state, picture, list end, address, row length, count, skip, first 4 data bytes at the target offset 4 (0 when shorter)
API int ss_writes(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 most, u32 limit, u32 lo, u32 hi, u32* out, int max, int threads) {
  std::atomic<int> next{0}, hits{0};
  auto job = [&] { Work w; w.ram = ram0; memset(w.ram.data() + 0x32D560, 0, 0x60); Base c;
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN);
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit);
        if(why != S_HALT) for(auto& z : w.g.log) if(z.write && z.dram >= lo && z.dram < hi) { int h = hits++; if(h < max) { u32* o = out + 8 * h; o[0] = ids[i], o[1] = j, o[2] = E, o[3] = z.dram, o[4] = z.length + 8, o[5] = z.count, o[6] = z.skip; memcpy(o + 7, (u8*)z.data + 4, 4); } }
        w.g.rollback(); } } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join(); return hits; }
