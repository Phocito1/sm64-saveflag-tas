"""Turn a run (json, one u32 per controller poll) into a Mupen .m64, the usual input file format. Power-on start, one controller.
    python scripts/make_m64.py <movie.json> <out.m64> <VI of the last input> <author text> <description>"""
import hashlib, json, pathlib, struct, sys
R = pathlib.Path(__file__).resolve().parents[1]
src, out, vis, author, desc = sys.argv[1:6]
e = [int(v, 16) for v in json.load(open(src))["input"]]
rom = (R / "roms/baserom.us.z64").read_bytes()
assert hashlib.sha1(rom).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
h = bytearray(0x400)
h[0:4] = b"M64\x1a"
uid = int.from_bytes(hashlib.sha1(struct.pack(f">{len(e)}I", *e)).digest()[:4], "little")  # no clock time or machine data
struct.pack_into("<IIIIBBH", h, 4, 3, uid, int(vis), 0, 60, 1, 0)
struct.pack_into("<IH", h, 0x18, len(e), 2)      # samples, start type 2 = power-on
struct.pack_into("<I", h, 0x20, 1)               # controller 1 present, no pak
h[0xC4:0xE4] = rom[0x20:0x34].ljust(32, b"\0")
h[0xE4:0xE8] = rom[0x10:0x14]                    # same byte order as in the 2016 file
h[0xE8:0xEA] = rom[0x3E:0x3F] + b"\0"
a, d = author.encode(), desc.encode()
assert len(a) < 222 and len(d) < 256, (len(a), len(d))
h[0x222:0x222 + len(a)] = a
h[0x300:0x300 + len(d)] = d
pathlib.Path(out).write_bytes(bytes(h) + struct.pack(f">{len(e)}I", *e))
raw = pathlib.Path(out).read_bytes()
assert list(struct.unpack_from(f">{(len(raw) - 0x400) // 4}I", raw, 0x400)) == e
print("polls", len(e), "bytes", len(raw), "sha1", hashlib.sha1(raw).hexdigest())
