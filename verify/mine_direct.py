"""Main session's own check of a no-Bowser file: fresh machine, power-on, controller input only, S-16 sound model (interpreters).
    python verify/mine_direct.py <movie.json> <out.txt> <phase> <last vi>
Logs level, debug byte, save flags, sound flag and whether the game still runs; stores the picture on screen at the end."""
import ctypes as C, hashlib, json, pathlib, struct, sys, zlib
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "scripts"))
import n64
n64.DLL = R / "external/n64headless_cm/libn64.dll"
rom = R / "roms/baserom.us.z64"
assert hashlib.sha1(rom.read_bytes()).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
raw = pathlib.Path(sys.argv[1]).read_bytes()
e = [int(v, 16) for v in json.loads(raw)["input"]]
last = max(i for i, v in enumerate(e) if v) + 1
m = n64.N64(rom=rom, recompiler=False)
for k, v in ((3, 32), (4, int(sys.argv[3])), (5, 5)):
    m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))


def no(*a, **k):
    raise RuntimeError("blocked")


for n in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, n, no)
m.movie(e)
S, out = n64.sym, open(sys.argv[2], "w")
print("movie sha1", hashlib.sha1(raw).hexdigest(), "phase", sys.argv[3], "last poll", last, file=out, flush=True)
old, done = None, None
while m.vi < int(sys.argv[4]):
    m.frame()
    now = (m.s16(S("gCurrLevelNum")), f"{m.u32(S('gDebugLevelSelect')):08x}", f"{m.u32(0x80207708):08x}", f"{m.u32(S('sAudioEnabled')):08x}")
    if now != old:
        print(f"vi {m.vi} poll {m.polls} level {now[0]} debug {now[1]} flags {now[2]} audio {now[3]} timer {m.u32(S('gGlobalTimer'))}", file=out, flush=True)
        old = now
    if done is None and m.polls >= last:
        done = m.vi
        print(f"vi {m.vi} poll {m.polls} last input", file=out, flush=True)
    if m.vi % 500 == 0 and m.vi > 5000:
        print(f"vi {m.vi} timer {m.u32(S('gGlobalTimer'))}", file=out, flush=True)
# picture: 320 x 240, 16 bit, last finished buffer
b = m.read([0x8038F800, 0x803B5000][0], 320 * 240 * 2)
rows = b"".join(b"\0" + b"".join(bytes(((p >> 11 & 31) << 3, (p >> 6 & 31) << 3, (p >> 1 & 31) << 3)) for p in struct.unpack(">320H", b[y * 640:y * 640 + 640])) for y in range(240))
chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
pathlib.Path(sys.argv[2]).with_suffix(".png").write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 320, 240, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
print(f"end vi {m.vi} poll {m.polls} timer {m.u32(S('gGlobalTimer'))}", file=out, flush=True)
