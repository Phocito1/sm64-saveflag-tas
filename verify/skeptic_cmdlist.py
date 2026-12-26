"""Read-only: decode the audio command list of the derailed task, to see which synthesis.c branch derailed the RSP.
    python verify/skeptic_cmdlist.py <log>
Compares with the DMAs of the same task and counts writes per audio task before it."""
import ctypes as C
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
out = open(sys.argv[1], "w")
NAMES = ("SPNOOP ADPCM CLEARBUFF ENVMIXER LOADBUFF RESAMPLE SAVEBUFF SEGMENT SETBUFF SETVOL DMEMMOVE LOADADPCM MIXER "
         "INTERLEAVE POLEF SETLOOP").split()
entries = [int(v, 16) for v in json.loads((ROOT / "runs/trigger_natural.json").read_text())["input"]]
d = C.CDLL(str(ROOT / "external/n64headless/libn64.dll"))
d.n64_polls.restype = C.c_uint64
assert d.n64_init(str(ROOT / "roms/baserom.us.z64").encode(), str(ROOT / "external/ares-src/mia/Firmware/Nintendo 64").encode(), b"", 0, 1) == 0
d.n64_movie((C.c_uint32 * len(entries))(*entries), len(entries))
while d.n64_polls() < 2440:
    d.n64_frame()
d.n64_dma_log(1)
vi, normal = 0, []
while True:
    d.n64_frame()
    n = d.n64_dma_count()
    b = (C.c_uint32 * (8 * max(n, 1)))()
    d.n64_dma_get(b)
    d.n64_dma_log(1)
    es = [tuple(b[i * 8:i * 8 + 8]) for i in range(n)]
    if any(e[4] for e in es):
        break
    assert d.n64_polls() < 2495
long = next(e for e in es if e[4])
task = [e for e in es if e[7] == long[7]]
start = next(e for e in task if e[2] == 0x380)[1]
buf = C.create_string_buffer(long[1] - start)
d.n64_read_rdram(C.c_uint32(start), buf, len(buf))
print(f"list {start:06x} to {long[1]:06x}, {len(buf) // 8} commands; first re-read (DMEM lost) is after the last normal chunk", file=out)
chunks = [e for e in task if e[2] == 0x380][:3]
print("first list reads:", [(hex(e[1]), hex(e[3])) for e in chunks], file=out)
for i in range(0, len(buf), 8):
    w0, w1 = struct.unpack_from(">II", buf.raw, i)
    mark = "   <-- bad pan value" if any(v in (0x3F7E, 0x3F7E + 0x5C0, 0x3F7E + 0x110, 0x3F7E + 0x4C0) or 0x3E00 <= v <= 0x4800
                                         for v in (w0 & 0xFFFF, w1 >> 16, w1 & 0xFFFF)) else ""
    print(f"{start + i:06x} {w0:08x} {w1:08x} {NAMES[w0 >> 24] if w0 >> 24 < 16 else '?'}{mark}", file=out)
