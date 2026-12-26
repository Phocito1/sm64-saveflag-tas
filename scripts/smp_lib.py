"""Helpers for the sound sample study (strategy 1). RESEARCH ONLY where a state is loaded or RAM is written.

Sim = the standalone RSP interpreter in scripts/smp (built by scripts/smp/build.ps1).
"""
import ctypes as C
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
BOOT = (ROOT / "external/sm64/build/us/rsp/rspboot.bin").read_bytes()
STOP = {1: "BREAK", 2: "LIMIT", 3: "UNIMP", 4: "LONG", 5: "IMEM", 6: "HALT", 7: "HIT"}


class Sim:
    def __init__(self):
        self.d = C.CDLL(str(ROOT / "external/smp/smp_rsp.dll"))

    def load(self, ram, dmem, imem, regs=None):
        self.d.smp_load(ram, dmem, imem)
        self.d.smp_regs((C.c_uint32 * 32)(*(regs or [0] * 32)))

    def run(self, pc, limit=20000000, stop_long=False, stop_imem=False):
        self.why = STOP[self.d.smp_run(pc, limit, int(stop_long), int(stop_imem))]
        n = self.d.smp_log(None, 0)
        b = C.create_string_buffer(64 * max(n, 1))
        self.d.smp_log(b, n)
        self.log = [struct.unpack_from("<8I", b.raw, 64 * i) + (b.raw[64 * i + 32:64 * i + 64],) for i in range(n)]
        n = self.d.smp_cmds(None, 0)
        c = (C.c_uint32 * max(n, 1))()
        self.d.smp_cmds(c, n)
        self.cmds = [tuple(c[i:i + 5]) for i in range(0, n, 5)]
        ram, dm, r, info = C.create_string_buffer(0x400000), C.create_string_buffer(4096), (C.c_uint32 * 32)(), (C.c_uint32 * 3)()
        self.d.smp_mem(ram, dm, r, info)
        self.ram, self.dmem, self.regs, self.instr, self.pc = ram.raw, dm.raw, list(r), info[0], info[1]
        return self.why


def capture(m, vis, sym, want=None):
    """Run `vis` VIs and copy RDRAM, DMEM and IMEM each time an audio task is about to start (no writes)."""
    out = []

    def hook(pc):
        d, im = m.rsp_mem()
        if struct.unpack_from(">I", d, 0xFC0)[0] == 2 and (want is None or want(len(out))):
            im = BOOT + im[len(BOOT):]          # the boot code may still be on its way by CPU-started DMA
            out.append(dict(vi=m.vi, task=m.rsp_tasks, ram=m.rdram(), dmem=d, imem=im, list=struct.unpack_from(">II", d, 0xFC0 + 0x30)))
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu([sym("osSpTaskStartGo")], hook)
    for _ in range(vis):
        m.frame()
    return out
