// S-11: first derailed task offline, picture x RSP state x list end. Hit = the byte 0x32D58C (gDebugLevelSelect) in RDRAM is not 0 afterwards, whatever the shape of the write.
// Also counted in the same pass: tasks that change the save flags with bit 0x80 or 0x20 (door, for comparison), and distinct small single-row writes around the target (how dense that area is).
// Build: clang++ -O3 -march=native -std=c++20 -shared -static -o external/ss/ss_eval.dll scripts/ss_eval.cpp
#include "fast_eval.cpp"
#include <unordered_set>
static std::unordered_set<u64> NEAR_; static std::mutex nm; static u32 HIST[0x20000], BANK[256];        // HIST: 8-byte steps from 0x300000, distinct (address, data) of writes of at most 64 bytes
API void ss_hist(u32* h, u32* b) { memcpy(h, HIST, sizeof HIST); memcpy(b, BANK, sizeof BANK); }
API int ss_ramcheck(u8* out) { memcpy(out, ram0.data() + 0x32D560, 0x60); return ram0.size(); }
// out: 28 words per hit: state, picture, list end, stop, blocks written, blocks in code/data/bss outside the target line pair, address/length/count/skip of the first write over the byte, 0x32D570..0x32D5B0 afterwards (16 words), flags word, pad
API int ss_cells(const int* ids, int n, const u8* fbs, int m, const u32* Es, int ne, u32 most, u32 limit, u32* out, int max, int threads, u64* tally) {
  std::atomic<int> next{0}, hits{0}; std::atomic<u64> ev{0}, br{0}, door{0}, dp{0}; std::mutex mu;
  auto job = [&] { Work w; w.ram = ram0; memset(w.ram.data() + 0x32D560, 0, 0x60); Base c; u64 e = 0, b0 = 0, dr = 0; std::unordered_set<u64> S; std::vector<std::pair<u64, u32>> fresh; u8 old[0x30]; memcpy(old, w.ram.data() + 0x207700, 0x30);
    for(int q; (q = next++) < n * m; ) { int j = q / n, i = q % n; memcpy(w.ram.data() + FB, fbs + size_t(j) * FN, FN); bool any = false;
      Base& b = *B[ids[i]]; memcpy(w.ram.data() + HA, b.heap.data(), HN); c.s = b.s; c.s.maxUndo = most;
      for(int x = 0; x < ne; x++) { u32 E = Es[x], d = E - b.E; c.s.dra = E; c.s.r[2] = b.s.r[2] + d; c.s.r[28] = b.s.r[28] + d;
        int why = one(w, c, limit); e++; b0 += why == S_BREAK;
        for(auto& z : w.g.log) if(z.write && !z.count && z.length <= 56 && z.dram < 0x400000) { u64 h = fnv(fnv(1469598103934665603ull, &z.dram, 4), z.data, 8); if(S.insert(h).second) fresh.push_back({h, z.dram}); }
        if(why != S_HALT) { const u8* p = w.ram.data();
          if((p[0x20770B] & 0xA0) && memcmp(p + 0x207708, old + 8, 4)) { dr++; if(!any) dp++; any = true; }
          if(p[0x32D58C]) { std::lock_guard<std::mutex> l(mu); int h = hits++; if(h < max) { u32* o = out + 28 * h; memset(o, 0, 112); o[0] = ids[i], o[1] = j, o[2] = E, o[3] = why, o[4] = w.g.undo.size();
              for(auto& u : w.g.undo) o[5] += (u.a >= 0x246000 && u.a < 0x38F800 && (u.a < 0x32D588 || u.a >= 0x32D5A8));
              for(auto& z : w.g.log) if(z.write && !o[6]) { u32 row = z.length + 8, st = row + z.skip; if(z.dram <= 0x32D58C && (0x32D58C - z.dram) / st <= z.count && (0x32D58C - z.dram) % st < row) o[6] = z.dram, o[7] = row, o[8] = z.count, o[9] = z.skip; }
              for(int k = 0; k < 16; k++) o[10 + k] = Rsp::rd32(p + 0x32D570 + 4 * k); o[26] = Rsp::rd32(p + 0x207708); } } }
        w.g.rollback(); } }
    ev += e; br += b0; door += dr; std::lock_guard<std::mutex> l(nm); for(auto& f : fresh) if(NEAR_.insert(f.first).second) { BANK[f.second >> 16 & 255]++; if(f.second >= 0x300000 && f.second < 0x400000) HIST[(f.second - 0x300000) >> 3]++; } };
  std::vector<std::thread> t; for(int i = 0; i < threads; i++) t.emplace_back(job); for(auto& x : t) x.join();
  tally[0] = ev, tally[1] = br, tally[2] = door, tally[3] = dp; return hits;
}
