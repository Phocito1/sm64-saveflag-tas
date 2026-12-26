"""S-18: makes scripts/sv_rsp.hpp (copy of pool/rsp_pool.hpp with a call before every instruction) and builds external/sv/sv_trace.dll, which prints chosen registers at chosen addresses."""
import pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; s = (R / "scripts/pool/rsp_pool.hpp").read_text()
a = "      u32 i = rd32(im + pc), here = pc,"; assert s.count(a) == 1
s = s.replace(a, "      if(hook) hook(*this, pc);\n" + a).replace("  u32 maxUndo = 0; ", "  void (*hook)(Rsp&, u32) = nullptr;\n  u32 maxUndo = 0; ", 1); assert "void (*hook)" in s
(R / "scripts/sv_rsp.hpp").write_text("// S-18: made by sv_mktrace.py from pool/rsp_pool.hpp, plus a hook before every instruction\n" + s)
(R / "scripts/sv_trace.cpp").write_text(r'''// S-18, made by sv_mktrace.py: replay of one derailed task with a register trace. tr_run(pod, ram base, fb, E, limit, pcs, n, out, max): one record per visit of a listed address: pc, r0..r31, v0..v31 (8 x s16 each), DMEM words at 0xf90..0xfdf
#include "sv_rsp.hpp"
#define API extern "C" __declspec(dllexport)
static const u32 HA = 0x1C0000, HN = 0x47000, FB = 0x3B5000, FN = 0x25800;
struct Pod { u8 d[4096], im[4096]; u32 r[32]; s16 v[32][8]; s64 acc[8]; bool cl[8], ch[8], ccl[8], cch[8], ce[8]; u32 spa, dra, status, sem, cspa, cdra, nextPc, stopPc, E; };
static bool want[4096]; static std::vector<u32> rec; static size_t cap;
static void hk(Rsp& g, u32 pc) { if(!want[pc & 0xffc] || rec.size() >= cap * 181) return; rec.push_back(pc); for(int i = 0; i < 32; i++) rec.push_back(g.r[i]); for(int i = 0; i < 32; i++) for(int k = 0; k < 4; k++) rec.push_back(u32(u16(g.v[i][2 * k])) << 16 | u16(g.v[i][2 * k + 1])); for(int k = 0; k < 20; k++) rec.push_back(Rsp::rd32(g.d + 0xf90 + 4 * k)); }
API int tr_run(const u8* in, const u8* fb, u32 E, u32 limit, const u32* pcs, int n, u32* out, int max, u32* info) {
  static Rsp g; const Pod* p = (const Pod*)in; std::vector<u8> ram(0x400000); memcpy(ram.data() + HA, in + sizeof(Pod), HN); memcpy(ram.data() + FB, fb, FN); g = Rsp(); g.ram = ram.data();
#define C1(x) memcpy(g.x, p->x, sizeof g.x);
#define C2(x) g.x = p->x;
  C1(d) C1(im) C1(r) C1(v) C1(acc) C1(cl) C1(ch) C1(ccl) C1(cch) C1(ce) C2(spa) C2(dra) C2(status) C2(sem) C2(cspa) C2(cdra) C2(nextPc) C2(stopPc)
  u32 d = E - p->E; g.dra = E; g.r[2] += d; g.r[28] += d; g.stopImem = false; g.stopEnd = false; g.keepReads = true; g.logUndo = false; g.hook = hk;
  memset(want, 0, sizeof want); for(int i = 0; i < n; i++) want[pcs[i] & 0xffc] = true; rec.clear(); cap = max; int why = g.run(p->stopPc, limit); info[0] = why; info[1] = g.instr; info[2] = g.stopPc;
  memcpy(out, rec.data(), rec.size() * 4); return rec.size() / 181; }
''')
subprocess.run([sys.executable, str(R / "scripts/sv_build.py"), "sv_trace"])
