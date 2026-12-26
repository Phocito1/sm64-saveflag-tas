// RESEARCH ONLY, offline. From one RSP state (made by scripts/imm_brute.py) try every RDRAM address as microcode source or list pointer.
//   brute.exe <ram> <state.bin> <mode> <lo> <hi> <limit> <out.txt>
// state.bin: dmem 4096, imem 4096, 32 registers, sp address, dram address, r1 (= 2 * opcode), little endian words.
// modes: code8  handler 0x008: loads IMEM from DMEM word 0xFD0          (value = address)
//        codes  handler <value>: any handler address with the row's own pixels, r2 = sign extended pixel (value = pixel)
//        codec  handler 0x00C: loads IMEM from the word that holds the handler pixel (value = 0x000Cpppp.. address)
//        list   handler 0x088: list pointer from DMEM word r1 + 0x30     (value = address)
#include "rsp_any.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <map>
static std::vector<u8> rd(const char* p) { FILE* f = fopen(p, "rb"); if(!f) { printf("no %s\n", p); exit(1); } std::vector<u8> v; u8 b[65536]; size_t n; while((n = fread(b, 1, sizeof b, f))) v.insert(v.end(), b, b + n); fclose(f); return v; }
int main(int c, char** a) {
  auto ram = rd(a[1]), st = rd(a[2]); auto orig = ram; std::string mode = a[3];
  u32 lo = strtoul(a[4], 0, 0), hi = strtoul(a[5], 0, 0), limit = strtoul(a[6], 0, 0); FILE* out = fopen(a[7], "w");
  const u32* x = (const u32*)(st.data() + 8192); u32 step = mode == "codes" ? 1 : 8;
  std::map<std::string, u32> t; Rsp g; g.stopImem = false; g.keepReads = false;
  const char* names[] = {"", "BREAK", "LIMIT", "UNIMP", "LONG", "IMEM", "HALT", "HIT"};
  for(u32 v = lo; v < hi; v += step) {
    memcpy(g.d, st.data(), 4096); memcpy(g.im, st.data() + 4096, 4096); memcpy(g.r, x, 128); g.spa = x[32], g.dra = x[33]; u32 r1 = x[34];
    memset(g.v, 0, sizeof g.v); memset(g.acc, 0, sizeof g.acc); memset(g.cl, 0, 8); memset(g.ch, 0, 8); memset(g.ccl, 0, 8); memset(g.cch, 0, 8); memset(g.ce, 0, 8);
    g.ram = ram.data(); g.log.clear(); g.undo.clear(); g.bad = g.vbad = g.rdp = g.cmds = g.sem = 0; g.r[1] = r1;
    u32 pc;
    if(mode == "code8") { g.sw(0xfd0, v); g.r[2] = 0x0009; pc = 0x008; }
    else if(mode == "codes") { g.sh(0x10 + r1, v); g.r[2] = s16(v); pc = v & 0xffc; }
    else if(mode == "codec") { g.sw(0x10 + r1, v); g.r[2] = s16(v >> 16); pc = v >> 16 & 0xffc; }
    else { g.sw(r1 + 0x30, v); g.sh(0x10 + r1, 0x0089); g.r[2] = 0x0089; pc = 0x088; }
    s32 why = g.run(pc, limit);
    bool w = false, low = false, hit = false;
    for(auto& e : g.log) if(e.write) { w = true; if(e.dram < 0x400000) low = true;
      u32 span = (e.length + 8 + e.skip) * (e.count + 1); if(e.dram <= 0x33b250 && e.dram + span > 0x33b250) hit = true; }
    const u8* m = ram.data();
    u32 opw = m[0x33b252] << 8 | m[0x33b253]; s16 tm = m[0x33b254] << 8 | m[0x33b255];
    bool same250 = !memcmp(m + 0x33b250, orig.data() + 0x33b250, 8);
    bool cred = !same250 && (opw == 0x17 || opw == 0x15) && tm > 0;
    bool zero = true; for(u32 k = 0x24aee8; zero && k < 0x24afd8; k++) zero = m[k] == 0;
    bool act = g.rd32(m + 0x33b17c) == 0x131a;
    std::string s = names[why];
    t[s]++; t["runs"]++; if(w) t["writes"]++; if(low) t["writes below 4MB"]++; if(low && why == 1) t["writes below 4MB and ends"]++;
    if(hit) t["range covers 33b250"]++; if(!same250) t["33b250 changed"]++; if(!same250 && why == 1) t["33b250 changed and ends"]++;
    if(g.rdp) t["rdp start"]++; if(g.vbad) t["vector op skipped"]++;
    if(cred || zero || act) {
      std::string k = cred ? "CRED" : zero ? "ZERO" : "ACT"; t[k + (why == 1 ? " ends" : " hangs")]++;
      fprintf(out, "%s %06x stop %s pc %03x instr %u vbad %u undo %zu writes", k.c_str(), v, names[why], g.stopPc, g.instr, g.vbad, g.undo.size());
      int n = 0; for(auto& e : g.log) if(e.write && n++ < 6) fprintf(out, " [%06x sp %04x len %x x%u skip %x]", e.dram, e.sp, e.length + 8, e.count + 1, e.skip);
      fprintf(out, "\n"); fflush(out);
    }
    g.rollback();
  }
  fprintf(out, "TALLY %s %x-%x", mode.c_str(), lo, hi); for(auto& [k, n] : t) fprintf(out, " | %s %u", k.c_str(), n); fprintf(out, "\n"); fclose(out);
}
