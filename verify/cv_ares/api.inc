
API void n64_rob_knob(int k, long long v) {
  auto& h = N::headless;
  if(k == 1) h.cvPhase = v;
  if(k == 2) h.cvParity = v;
  if(k == 3) h.cvOpen = v;
  if(k == 4) h.cvHz = v;
  if(k == 5) h.cvPi = v;
  if(k == 6) h.cvLag = v;
}
API u32 n64_cv_events(u32* out) {
  auto& e = N::headless.cvEv;
  if(out) memcpy(out, e.data(), e.size() * sizeof(e[0]));
  return e.size();
}
