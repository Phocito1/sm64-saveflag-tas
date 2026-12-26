"""RESEARCH ONLY. Where does the PIF block FF010401 xxxxxxxx go when the audio microcode reads it as a command?
Dispatch index = (w0 >> 23) & 0xFE (rsp/audio.s:229-236). Dumps IMEM from an audio task and disassembles near the target."""
import pathlib
import subprocess
from pay_lib import *

m = castle(extra=60)
got = {}


def hook(pc):
    pc |= 0x80000000
    if pc == sym("osSpTaskStartGo"):
        got["type"] = m.u32(m.reg(4) & 0xFFFFFFFF)
    elif got.get("type") == 2 and "imem" not in got:
        got["dmem"], got["imem"] = m.rsp_mem()


m.recompiler(cpu=False, rsp=True)
m.on_cpu([sym("osSpTaskStartGo"), sym("handle_sp_complete")], hook)
m.frame(6)
d, i = got["dmem"], got["imem"]
idx = (0xFF010401 >> 23) & 0xFE
t = int.from_bytes(d[0x10 + idx:0x12 + idx], "big")
print("index", hex(idx), "handler halfword", hex(t), "-> IMEM", hex(t & 0xFFC))
f = ROOT / "runs/pay_imem.bin"
f.write_bytes(i)
od = next((ROOT / "external/mips64/bin").glob("*elf-objdump.exe"))
a = t & 0xFFC
print(subprocess.run([str(od), "-D", "-b", "binary", "-m", "mips:4300", "-EB", f"--start-address={max(a - 8, 0)}",
                      f"--stop-address={min(a + 0x90, 0x1000)}", str(f)], capture_output=True, text=True).stdout)
