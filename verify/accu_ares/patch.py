"""Makes external/accu_src, a private copy of external/xr_src used ONLY to run the Accu64 test ROM. RESEARCH core, never used for a run.
Three changes against xr_src:
1. SI::writeForceFinish also clears dmaBusy and the two state fields. Upstream ares (v148 and master on 2026-12-26) clears only ioBusy and removes
   the event that would have cleared the rest, so SI_STATUS stays at 0x9b1 for ever and Accu64 stops on a libdragon assertion.
2. Bus::freezeUnmapped no longer stops the CPU (reads give 0, writes do nothing). Tests 1243, 1282 and 1283 need this; with 1265 and 1266 (change 1)
   they are the five tests Accu64's docs/emulators.md tells ares users to leave out, so scores leave them out too.
3. Text the ROM writes to the ISViewer debug port is kept in a buffer that the host can read.
Neither touches audio, RSP, DMA or CPU timing. AI knob (k=3): 0 as ares, 1 = value brought up to date, 2 = lowest 3 bits zero, 3 = both."""
import pathlib, shutil
R = pathlib.Path(__file__).resolve().parents[2]
S = R / "external/accu_src"
if not S.exists():
    shutil.copytree(R / "external/xr_src", S)


def sub(path, old, new, n=1):
    p = S / path
    t = p.read_bytes().decode()
    if new in t:
        return
    assert t.count(old) == n, (path, old, t.count(old))
    p.write_bytes(t.replace(old, new).encode())


sub("ares/n64/si/io.cpp", "auto SI::writeForceFinish() -> void {\n  io.ioBusy = 0;", "auto SI::writeForceFinish() -> void {\n  io.ioBusy = 0; io.dmaBusy = 0; io.pchState = 0; io.dmaState = 0;")
sub("ares/n64/cartridge/isviewer.cpp", "auto Cartridge::ISViewer::messageChar(char c) -> void {", "auto Cartridge::ISViewer::messageChar(char c) -> void {\n  headless.isv.push_back(c);")
sub("ares/n64/memory/bus.hpp", "access to RCP unmapped area: 0x\", hex(address, 8L), \" (PC: \", hex(cpu.ipu.pc, 8L), \")\");", "access to RCP unmapped area: 0x\", hex(address, 8L), \" (PC: \", hex(cpu.ipu.pc, 8L), \")\"); return;")
D = R / "verify/accu_ares"
X = R / "verify/xr_ares"
h = (X / "hooks.hpp").read_text()
assert h.count("  bool dmaLog = false;") == 1
(D / "hooks.hpp").write_text(h.replace("  bool dmaLog = false;", "  std::string isv;  // ISViewer text\n  bool dmaLog = false;"))
(D / "api.inc").write_text((X / "api.inc").read_text() + """
// Accu64: ISViewer text. Copies up to n bytes from offset at, returns the total length.
API u32 n64_isv(char* out, u32 at, u32 n) {
  auto& s = N::headless.isv;
  if(at < s.size()) memcpy(out, s.data() + at, std::min<size_t>(n, s.size() - at));
  return s.size();
}
""")
(D / "CMakeLists.txt").write_text((X / "CMakeLists.txt").read_text().replace("external/xr_src", "external/accu_src").replace("n64headless_xr", "n64headless_accu"))
(D / "build.sh").write_bytes((X / "build.sh").read_text().replace("verify/xr_ares", "verify/accu_ares").replace("n64headless_xr", "n64headless_accu").replace("-j 6", "-j 8").encode())
print("ok")
