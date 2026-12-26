"""Adds the store/load/call watch to OUR OWN copy of the ares tree (external/n64headless_cor/src). Safe to run twice."""
import pathlib
import sys

SRC = pathlib.Path(__file__).resolve().parents[2] / "external/n64headless_cor/src/ares/n64"
EDITS = [
    ("cpu/cpu.cpp", "  if(headless.cpuHook) headless.cpuCheck(address);\n",
     "  if(headless.cpuHook) headless.cpuCheck(address);\n  if(cor.on) cor.step((u32)address, instruction);\n"),
    ("cpu/cpu.hpp", "    return read<Size>(devirtualize<Read, Size>(vaddr));\n",
     "    if(cor.on) cor.load((u32)vaddr, Size);\n    return read<Size>(devirtualize<Read, Size>(vaddr));\n"),
    ("cpu/cpu.hpp", "    return write<Size>(devirtualize<Write, Size>(vaddr, alignedError), data);\n",
     "    if(cor.on) cor.store((u32)vaddr, Size, data);\n    return write<Size>(devirtualize<Write, Size>(vaddr, alignedError), data);\n"),
    ("cpu/exceptions.cpp", "  self.debugger.exception(code);\n",
     "  if(cor.on && code) cor.exception(code, (u32)self.ipu.pc);\n  self.debugger.exception(code);\n"),
]
for name, old, new in EDITS:
    p = SRC / name
    t = p.read_text(encoding="utf-8")
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if new in t:
        print("already", name)
        continue
    if t.count(old) != 1:
        sys.exit(f"{name}: {t.count(old)} matches")
    p.write_text(t.replace(old, new).replace("\n", nl), encoding="utf-8", newline="")
    print("patched", name)
