"""Switch n64.py to the build that draws real pictures (scripts/rsp_vulkan). Import this before creating a console.

    python scripts/rsp_vk.py <movie.json> <out_prefix> [extra VIs]   saves the VI picture and framebuffer 1 as PNG
"""
import pathlib
import struct
import sys
import zlib

import n64

n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"


def png(path, w, h, rgb):
    raw = b"".join(b"\0" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    pathlib.Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                                   + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def rgb16(data):
    out = bytearray()
    for (p,) in struct.iter_unpack(">H", data):
        out += bytes(((p >> 11) * 255 // 31, (p >> 6 & 31) * 255 // 31, (p >> 1 & 31) * 255 // 31))
    return bytes(out)


if __name__ == "__main__":
    from tas import Tas
    m = n64.N64()
    e = Tas.load_movie(sys.argv[1])
    m.movie(e)
    while m.polls < len(e):
        m.frame(10)
    m.frame(int(sys.argv[3]) if len(sys.argv) > 3 else 30)
    r = m.rdram()
    for i in range(3):
        fb = r[0x38F800 + i * 0x25800:0x38F800 + (i + 1) * 0x25800]
        print("framebuffer", i, "nonzero bytes", sum(1 for b in fb if b))
        png(f"{sys.argv[2]}_fb{i}.png", 320, 240, rgb16(fb))
    print("vi", m.vi, "polls", m.polls, "level", m.s16(n64.sym("gCurrLevelNum")), "timer", m.u32(n64.sym("gGlobalTimer")))
