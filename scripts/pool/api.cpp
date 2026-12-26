// C interface for scripts/smp_lib.py. Build: scripts/smp/build.ps1
#include "rsp_pool.hpp"
#define API extern "C" __declspec(dllexport)
static Rsp g; static std::vector<u8> ramv(0x400000); static std::vector<u32> cl;
API void smp_load(const u8* ram, const u8* dmem, const u8* imem) { memcpy(ramv.data(), ram, 0x400000); g.ram = ramv.data(); memcpy(g.d, dmem, 4096); memcpy(g.im, imem, 4096); }
API void smp_regs(const u32* r) { memcpy(g.r, r, 128); memset(g.v, 0, sizeof g.v); memset(g.acc, 0, sizeof g.acc); memset(g.cl, 0, 8); memset(g.ch, 0, 8); memset(g.ccl, 0, 8); memset(g.cch, 0, 8); memset(g.ce, 0, 8); }
API int smp_run(u32 pc, u32 limit, int stopLong, int stopImem) { g.log.clear(); g.undo.clear(); g.logUndo = false; g.cmds = 0; g.bad = g.vbad = g.rdp = 0; cl.clear(); g.cmdlog = &cl; g.stopLong = stopLong; g.stopImem = stopImem; return g.run(pc, limit); }
API u32 smp_log(void* out, u32 max) { u32 n = std::min<u32>(max, g.log.size()); if(out) memcpy(out, g.log.data(), n * sizeof(Dma)); return g.log.size(); }
API u32 smp_cmds(u32* out, u32 max) { u32 n = std::min<u32>(max, cl.size()); if(out) memcpy(out, cl.data(), n * 4); return cl.size(); }
API void smp_mem(u8* ram, u8* d, u32* r, u32* info) { if(ram) memcpy(ram, g.ram, 0x400000); memcpy(d, g.d, 4096); memcpy(r, g.r, 128); info[0] = g.instr; info[1] = g.stopPc; info[2] = g.cmds; info[3] = g.bad; info[4] = g.vbad; info[5] = g.rdp; }
