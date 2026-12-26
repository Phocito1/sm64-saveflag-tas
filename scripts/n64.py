"""Python interface to the headless ares N64 core. One console per process.

    from n64 import N64, sym
    m = N64()                       # power-on, blank EEPROM, no Expansion Pak
    m.pad(START); m.frame(60)       # 60 VIs
    m.f32(sym("gMarioStates") + 0x3C)

Memory writes, states and breakpoint callbacks that change registers are research-only.
Run with external/venv/Scripts/python.exe.
"""
import ctypes as C
import functools
import pathlib
import re
import struct

ROOT = pathlib.Path(__file__).resolve().parents[1]
DLL = ROOT / "external/n64headless/libn64.dll"
PIF = ROOT / "external/ares-src/mia/Firmware/Nintendo 64"
MAP = ROOT / "external/sm64/build/us/sm64.us.map"

A, B, Z, START = 0x8000, 0x4000, 0x2000, 0x1000
DU, DD, DL, DR = 0x0800, 0x0400, 0x0200, 0x0100
L, R, CU, CD, CL, CR = 0x20, 0x10, 0x08, 0x04, 0x02, 0x01


def pad(buttons=0, x=0, y=0):
    """Pack one controller poll the way the hardware returns it."""
    return (buttons & 0xFFFF) << 16 | (x & 0xFF) << 8 | (y & 0xFF)


@functools.lru_cache(None)
def symbols():
    out = {}
    for line in MAP.read_text().splitlines():
        m = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*(=.*)?$", line)
        if m:
            out.setdefault(m[2], int(m[1], 16) & 0xFFFFFFFF)
    return out


def sym(name):
    return symbols()[name]


CPU_CB = C.CFUNCTYPE(None, C.c_uint32)
RSP_CB = C.CFUNCTYPE(None, C.c_uint32, C.c_uint32)


class N64:
    def __init__(self, rom=ROOT / "roms/baserom.us.z64", eeprom="", expansion=False, recompiler=True):
        d = self.d = C.CDLL(str(DLL))
        for f in ("n64_polls", "n64_reg"):
            getattr(d, f).restype = C.c_uint64
        for f in ("n64_r32", "n64_r16", "n64_r8", "n64_rsp_reg", "n64_rsp_tasks", "n64_dma_count",
                  "n64_save_state", "n64_image"):
            getattr(d, f).restype = C.c_uint32
        d.n64_freg.restype = C.c_float
        d.n64_set_freg.argtypes = [C.c_uint32, C.c_float]
        d.n64_set_reg.argtypes = [C.c_uint32, C.c_uint64]
        for f in ("n64_w32", "n64_w16", "n64_w8"):
            getattr(d, f).argtypes = [C.c_uint32, C.c_uint32]
        rc = d.n64_init(str(rom).encode(), str(PIF).encode(), str(eeprom).encode(),
                        int(expansion), int(recompiler))
        if rc:
            raise RuntimeError(f"n64_init failed: {rc}")
        self.vi = 0
        self._cb = {}

    # running
    def frame(self, n=1):
        for _ in range(n):
            self.d.n64_frame()
        self.vi += n

    def recompiler(self, cpu, rsp):
        self.d.n64_recompiler(int(cpu), int(rsp))

    # input: either hold one value, or play one entry per controller poll
    def pad(self, buttons=0, x=0, y=0):
        self.d.n64_pad(C.c_uint32(pad(buttons, x, y)))

    def movie(self, entries):
        self.d.n64_movie((C.c_uint32 * len(entries))(*entries), len(entries))

    @property
    def polls(self):
        return self.d.n64_polls()

    # CPU view of memory
    def u32(self, a): return self.d.n64_r32(C.c_uint32(a))
    def u16(self, a): return self.d.n64_r16(C.c_uint32(a))
    def u8(self, a): return self.d.n64_r8(C.c_uint32(a))
    def s16(self, a): return (self.u16(a) ^ 0x8000) - 0x8000
    def f32(self, a): return struct.unpack(">f", struct.pack(">I", self.u32(a)))[0]

    def read(self, a, n):
        buf = C.create_string_buffer((n + 3) & ~3)
        self.d.n64_read(C.c_uint32(a), buf, len(buf))
        return buf.raw[:n]

    def rdram(self, a=0, n=0x400000):
        """What the RSP sees: RDRAM without the CPU data cache."""
        buf = C.create_string_buffer(n)
        self.d.n64_read_rdram(C.c_uint32(a), buf, n)
        return buf.raw

    # research-only writes
    def w32(self, a, v): self.d.n64_w32(a, v & 0xFFFFFFFF)
    def w16(self, a, v): self.d.n64_w16(a, v & 0xFFFF)
    def w8(self, a, v): self.d.n64_w8(a, v & 0xFF)
    def wf32(self, a, v): self.w32(a, struct.unpack(">I", struct.pack(">f", v))[0])

    # registers
    def reg(self, i): return self.d.n64_reg(i)
    def set_reg(self, i, v): self.d.n64_set_reg(i, v & 0xFFFFFFFFFFFFFFFF)
    def freg(self, i): return self.d.n64_freg(i)
    def set_freg(self, i, v): self.d.n64_set_freg(i, v)

    # RSP
    def rsp_mem(self):
        buf = C.create_string_buffer(0x2000)
        self.d.n64_rsp_mem(buf)
        return buf.raw[:0x1000], buf.raw[0x1000:]

    def rsp_reg(self, i): return self.d.n64_rsp_reg(i)

    @property
    def rsp_tasks(self): return self.d.n64_rsp_tasks()

    # hooks: these need the interpreter (recompiler off for that processor)
    def on_cpu(self, addresses, fn):
        for a in self._cb.get("bits", ()):
            self.d.n64_break(C.c_uint32(a), 0)
        self._cb["bits"] = list(addresses)
        for a in addresses:
            self.d.n64_break(C.c_uint32(a), 1)
        self._cb["cpu"] = CPU_CB(fn) if fn else CPU_CB(0)
        self.d.n64_on_cpu(self._cb["cpu"])

    def on_rsp(self, fn):
        self._cb["rsp"] = RSP_CB(fn) if fn else RSP_CB(0)
        self.d.n64_on_rsp(self._cb["rsp"])

    def dma_log(self, on=True):
        """Return entries logged so far, then restart (or stop) the log.
        Entry: (write, dram, sp, length, count, skip, pc, task)."""
        n = self.d.n64_dma_count()
        buf = (C.c_uint32 * (8 * max(n, 1)))()
        self.d.n64_dma_get(buf)
        self.d.n64_dma_log(int(on))
        return [tuple(buf[i * 8:i * 8 + 8]) for i in range(n)]

    # states, research only
    def save(self):
        n = self.d.n64_save_state()
        buf = C.create_string_buffer(n)
        self.d.n64_state_copy(buf)
        return (self.vi, buf.raw)

    def load(self, state):
        self.vi, raw = state
        if self.d.n64_load_state(raw, len(raw)):
            raise RuntimeError("state rejected")

    def image(self):
        """Latest VI output as (width, height, bytes of 0xAARRGGBB little-endian)."""
        buf = (C.c_uint32 * (1280 * 1152))()
        wh = self.d.n64_image(buf, len(buf))
        w, h = wh >> 16, wh & 0xFFFF
        return w, h, bytes(memoryview(buf).cast("B")[:w * h * 4])
