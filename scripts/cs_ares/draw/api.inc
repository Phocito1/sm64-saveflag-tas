
// S-03 additions: event log and timing knobs
API void n64_rob_log(int on) { N::headless.evLog = on; N::headless.ev.clear(); }
API u32 n64_rob_count() { return N::headless.ev.size(); }
API void n64_rob_get(u32* out) { memcpy(out, N::headless.ev.data(), N::headless.ev.size() * sizeof(N::Headless::Ev)); }
API void n64_rob_knob(int k, long long v) {
  if(k == 0) N::headless.interleave = v;
  if(k == 1) N::headless.piExtra = v;
  if(k == 2) N::headless.spExtra = v;
  if(k == 3) N::headless.aiSync = v;
  if(k == 4) N::headless.aiPhase = v;
  if(k == 5) N::headless.rspx = v;
  if(k == 6) { N::headless.wordLog = v; N::headless.words.clear(); }
  if(k == 7) N::headless.dpIdle = v;
}
API u64 n64_rob_time() { return N::headless.total + N::cpu.clock; }
API void n64_rob_reset() { N::vulkan.robReset(); }

// Accu64: ISViewer text. Copies up to n bytes from offset at, returns the total length.
API u32 n64_isv(char* out, u32 at, u32 n) {
  auto& s = N::headless.isv;
  if(at < s.size()) memcpy(out, s.data() + at, std::min<size_t>(n, s.size() - at));
  return s.size();
}

// cm: undefined RSP words that were executed: {task, pc, word, rt value}
API u32 n64_cm_words(u32* out, u32 at, u32 n) {
  auto& w = N::headless.words;
  if(out && at < w.size()) memcpy(out, w.data() + at, std::min<size_t>(n, w.size() - at) * sizeof(w[0]));
  return w.size();
}

// S-17: sound clock remainder of the older models, kept with a state
API u32 n64_cs_carry() { return (u32)N::headless.aiCarry; }
API void n64_cs_set_carry(u32 v) { N::headless.aiCarry = v; }
