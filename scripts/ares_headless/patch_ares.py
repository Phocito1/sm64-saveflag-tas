"""Adds the headless hooks to the ares v148 source tree. Safe to run more than once."""
import pathlib
import sys

ARES = pathlib.Path(__file__).resolve().parents[2] / "external/ares-src/ares"
EDITS = [
    ("n64/n64.hpp", "  #include <n64/accuracy.hpp>\n",
     "  #include <hooks.hpp>\n  #include <n64/accuracy.hpp>\n"),
    ("n64/controller/gamepad/gamepad.cpp", "auto Gamepad::read() -> n32 {\n",
     "auto Gamepad::read() -> n32 {\n  if(true) return headless.poll();\n"),
    ("n64/cpu/cpu.cpp",
     "auto CPU::instructionPrologue(u64 address, u32 instruction) -> void {\n",
     "auto CPU::instructionPrologue(u64 address, u32 instruction) -> void {\n"
     "  if(headless.cpuHook) headless.cpuCheck(address);\n"),
    ("n64/rsp/rsp.cpp", "auto RSP::instructionPrologue(u32 instruction) -> void {\n",
     "auto RSP::instructionPrologue(u32 instruction) -> void {\n"
     "  if(headless.onRsp) headless.onRsp(ipu.pc, instruction);\n"),
    ("n64/rsp/dma.cpp", "    dma.full    = {0,0};\n    dmaQueue(",
     "    dma.full    = {0,0};\n"
     "    if(headless.dmaLog) headless.dma.push_back({(u32)dma.busy.write, (u32)dma.current.dramAddress,\n"
     "      (u32)dma.current.pbusAddress | (u32)dma.current.pbusRegion << 12, (u32)dma.current.length,\n"
     "      (u32)dma.current.count, (u32)dma.current.skip,\n"
     "      dma.current.originCpu ? (u32)dma.current.originPc : (u32)ipu.pc, headless.rspTasks});\n"
     "    dmaQueue("),
    ("n64/rsp/io.cpp", "    if(data.bit( 0) && !data.bit( 1)) status.halted = 0;\n",
     "    if(data.bit( 0) && !data.bit( 1)) { if(status.halted) headless.rspTasks++; status.halted = 0; }\n"),
    ("n64/system/system.cpp", "  if(_vulkanNeedsLoad) {\n    vulkan.load(node);\n",
     "  if(_vulkanNeedsLoad) {\n    #if defined(VULKAN)\n    vulkan.load(node);\n    #endif\n"),
    # Without Vulkan nothing is drawn. Count whole commands so ones split across DMA chunks stay in sync.
    ("n64/rdp/render.cpp", "  while(command.current < command.end) {\n    u64 op = fetch();\n",
     "  while(command.current < command.end) {\n    u64 word = fetch();\n"
     "    if(headless.rdpSkip) { headless.rdpSkip--; continue; }\n"
     "    u32 code = word >> 56 & 0x3f;\n"
     "    if(code >= 0x08 && code <= 0x0f) headless.rdpSkip = 3 + (code & 4 ? 8 : 0) + (code & 2 ? 8 : 0) + (code & 1 ? 2 : 0);\n"
     "    if(code == 0x24 || code == 0x25) headless.rdpSkip = 1;\n"
     "    if(code == 0x29) syncFull();\n"
     "  }\n  while(false) {\n    u64 op = fetch();\n"),
]
for name, old, new in EDITS:
    path = ARES / name
    text = path.read_text(encoding="utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    if new in text:
        print("already patched", name)
        continue
    if text.count(old) != 1:
        sys.exit(f"{name}: expected one match, found {text.count(old)}")
    path.write_text(text.replace(old, new).replace("\n", nl), encoding="utf-8", newline="")
    print("patched", name)
