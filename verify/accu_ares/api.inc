
// S-03 additions: event log and timing knobs
API void n64_rob_log(int on) { N::headless.evLog = on; N::headless.ev.clear(); }
API u32 n64_rob_count() { return N::headless.ev.size(); }
API void n64_rob_get(u32* out) { memcpy(out, N::headless.ev.data(), N::headless.ev.size() * sizeof(N::Headless::Ev)); }
API void n64_rob_knob(int k, long long v) {
  if(k == 0) N::headless.interleave = v;
  if(k == 1) N::headless.piExtra = v;
  if(k == 2) N::headless.spExtra = v;
  if(k == 3) N::headless.aiSync = v;
}
API u64 n64_rob_time() { return N::headless.total + N::cpu.clock; }
API void n64_rob_reset() { N::vulkan.robReset(); }

// Accu64: ISViewer text. Copies up to n bytes from offset at, returns the total length.
API u32 n64_isv(char* out, u32 at, u32 n) {
  auto& s = N::headless.isv;
  if(at < s.size()) memcpy(out, s.data() + at, std::min<size_t>(n, s.size() - at));
  return s.size();
}
