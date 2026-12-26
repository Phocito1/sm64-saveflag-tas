"""S-10: tools for forced writes (RESEARCH ONLY, L2). Two ways to write:
  bus: as a CPU store past the cache (0xA0...). ares then drops its compiled code for that place, so the CPU sees new code when its cache line is refilled, like a console would.
  dma: straight into the RDRAM of the emulator, exactly what its SP DMA does (rsp/dma.cpp:61-62 -> rdram.ram.write). Compiled code stays old: an emulator error."""
import ctypes as C, struct, json, sys, pathlib
import n64
from n64 import N64, sym, ROOT
G, T, LV, AR, CR = sym("gMarioStates"), sym("gGlobalTimer"), sym("gCurrLevelNum"), sym("gCurrAreaIndex"), sym("gCurrCreditsEntry")

def movie(p):
    return [int(v, 16) for v in json.load(open(ROOT / p))["input"]]

class MBI(C.Structure):
    _fields_ = [("BaseAddress", C.c_uint64), ("AllocationBase", C.c_uint64), ("AllocationProtect", C.c_uint32), ("a", C.c_uint32), ("RegionSize", C.c_uint64), ("State", C.c_uint32), ("Protect", C.c_uint32), ("Type", C.c_uint32), ("b", C.c_uint32)]

def rdram_ptr(m):
    """Host address of emulated RDRAM (words are stored in host byte order), found by comparing memory, checked at several places."""
    k = C.windll.kernel32
    k.VirtualQuery.argtypes = [C.c_void_p, C.POINTER(MBI), C.c_size_t]; k.VirtualQuery.restype = C.c_size_t
    ram = m.rdram(0, 0x400000)
    want = struct.pack("<256I", *struct.unpack(">256I", ram[0x246000:0x246400]))
    a, i = 0, MBI()
    while k.VirtualQuery(a, C.byref(i), C.sizeof(i)):
        if i.State == 0x1000 and i.Protect == 4 and i.RegionSize >= 0x400000:
            blob = C.string_at(i.BaseAddress, i.RegionSize)
            j = blob.find(want)
            while j >= 0:
                b = i.BaseAddress + j - 0x246000
                if j >= 0x246000 and all(C.string_at(b + o, 64) == struct.pack("<16I", *struct.unpack(">16I", ram[o:o + 64])) for o in (0x33B170, 0x207700, 0x1000, 0x300000)):
                    return b
                j = blob.find(want, j + 4)
        a = i.BaseAddress + i.RegionSize
    raise RuntimeError("RDRAM not found")

def force(m, a, data, how="bus", ptr=None):
    a &= 0x7FFFFF
    if how == "bus":
        for i in range(0, len(data), 4):
            m.w32(0xA0000000 | a + i, int.from_bytes(data[i:i + 4], "big"))
    else:
        C.memmove(ptr + a, struct.pack(f"<{len(data) // 4}I", *struct.unpack(f">{len(data) // 4}I", data)), len(data))

def obs(m):
    return (m.s16(LV), m.s16(AR), m.u32(G + 12), m.u32(CR))

def state_at(path, vi, plain=True):
    """Play an input file from power-on with real pictures to video frame vi, save, and load that state into the fast core without pictures. -> (console, state, inputs)"""
    real = ROOT / "external/n64headless_vk/libn64.dll"
    n64.DLL = real
    e = movie(path)
    m = N64(); m.movie(e); m.frame(vi)
    s = m.save()
    if plain:
        n64.DLL = ROOT / "external/n64headless/libn64.dll"
        m = N64(); m.load(s); m.movie(e)
    return m, s, e
