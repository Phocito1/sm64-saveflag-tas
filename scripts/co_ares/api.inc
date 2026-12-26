
// S-03 additions: event log and timing knobs
API void n64_rob_log(int on) { N::headless.evLog = on; N::headless.ev.clear(); }
API u32 n64_rob_count() { return N::headless.ev.size(); }
API void n64_rob_get(u32* out) { memcpy(out, N::headless.ev.data(), N::headless.ev.size() * sizeof(N::Headless::Ev)); }
API void n64_rob_knob(int k, long long v) {
  if(k == 0) N::headless.interleave = v;
  if(k == 1) N::headless.piExtra = v;
  if(k == 2) N::headless.spExtra = v;
  if(k == 3) N::headless.aiSync = v;
  if(k == 4) N::headless.aiExact = v;
  if(k == 5) N::headless.spPer8 = v;
  if(k == 6) N::vi.clock += v;
  if(k == 7) N::headless.rdpDelay = v;
  if(k == 8) N::headless.seed = 0x9e3779b97f4a7c15ull * (u64)(2 * v + 1);
  if(k == 9) N::headless.piJit = v;
  if(k == 10) N::headless.spJit = v;
  if(k == 11) N::headless.missExtra = v;
  if(k == 12) N::headless.missJit = v;
  if(k == 13) N::headless.vclkAdd = v;
  if(k == 14) N::headless.oneShot = v;
  if(k == 15) N::headless.oneShotAdd = v;
  if(k == 16) N::headless.trace = v; if(v) N::headless.odds.clear();
  if(k == 17) N::ai.clock += v;
  if(k == 18) N::headless.rdpJit = v;
}
API u64 n64_rob_time() { return N::headless.total + N::cpu.clock; }
API void n64_rob_reset() { N::vulkan.robReset(); }

API u32 n64_co_count() { return N::headless.odds.size(); }
API void n64_co_get(u32* out) { memcpy(out, N::headless.odds.data(), N::headless.odds.size() * sizeof(N::Headless::Odd)); }
