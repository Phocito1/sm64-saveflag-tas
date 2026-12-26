"""S-03: patches a private copy of the ares tree (external/rob_src) with an event log and timing knobs. Nothing else is touched."""
import pathlib
A = pathlib.Path(__file__).resolve().parents[2] / "external/rob_src/ares/n64"
E = [
 ("cpu/cpu.cpp", "  jitClockTarget = 0;\n\n   vi.clock -= clocks;", "  jitClockTarget = 0;\n  headless.total += clocks;\n\n   vi.clock -= clocks;"),
 ("cpu/cpu.cpp", "min<s64>(Accuracy::CPU::JitInterleaving, ", "min<s64>(headless.interleave, "),
 ("rsp/io.cpp", "if(status.halted) headless.rspTasks++; status.halted = 0;", "if(status.halted) { headless.rspTasks++; headless.log(1, headless.total + cpu.clock, headless.rspTasks, dmem.read<Word>(0xfc0), dmem.read<Word>(0xff0)); } status.halted = 0;"),
 ("rsp/interpreter-ipu.cpp", "  status.halted = 1;\n  status.broken = 1;", "  status.halted = 1;\n  status.broken = 1;\n  headless.log(2, headless.total + Thread::clock, headless.rspTasks, 0, 0);"),
 ("rsp/dma.cpp", "dma.clock = (Thread::clock - thread.clock) - clocks;", "dma.clock = (Thread::clock - thread.clock) - clocks - headless.spExtra;"),
 ("pi/io.cpp", "cpu.queueInsert(Queue::PI_DMA_Write, dmaDuration(false));", "headless.log(3, headless.total + cpu.clock, io.pbusAddress, io.dramAddress, io.writeLength);\n    cpu.queueInsert(Queue::PI_DMA_Write, dmaDuration(false) + headless.piExtra);"),
 ("ai/io.cpp", "    data.bit(0,17) = io.dmaLength[0];\n", "    if(headless.aiSync) { s64 back = (s64)cpu.clock - Thread::clock; u32 n = back > 0 ? (back - 1) / dac.period + 1 : 0; data.bit(0,17) = io.dmaLength[0] > n * 4 ? io.dmaLength[0] - n * 4 : 0; }\n    else data.bit(0,17) = io.dmaLength[0];\n    headless.log(5, headless.total + cpu.clock, (u32)data, (u32)io.dmaCount, 0);\n"),
 ("ai/io.cpp", "    n18 length = data.bit(0,17) & ~7;\n", "    n18 length = data.bit(0,17) & ~7;\n    headless.log(4, headless.total + cpu.clock, (u32)io.dmaAddress[(u32)io.dmaCount & 1], (u32)length, (u32)io.dmaCount);\n"),
 # a derailed RSP can crash the RDP or leave half a command queued; ares keeps both outside the save state, so every later try in the same process is spoiled
 ("vulkan/vulkan.hpp", "  auto crashed() -> const char*;\n", "  auto crashed() -> const char*;\n  auto robReset() -> void;\n"),
 ("vulkan/vulkan.cpp", "auto Vulkan::crashed() -> const char* {\n", "auto Vulkan::robReset() -> void {\n  if(!implementation) return;\n  implementation->crash_error = nullptr;\n  implementation->queueSize = implementation->queueOffset = 0;\n}\n\nauto Vulkan::crashed() -> const char* {\n"),
]
for n, o, w in E:
    p = A / n
    raw = p.read_bytes().decode()
    crlf = "\r\n" in raw
    t = raw.replace("\r\n", "\n")
    if w in t:
        print("already", n)
        continue
    assert t.count(o) == 1, (n, o, t.count(o))
    t = t.replace(o, w)
    p.write_bytes((t.replace("\n", "\r\n") if crlf else t).encode())
    print("patched", n)
