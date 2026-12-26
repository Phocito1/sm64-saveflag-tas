"""Run one on-demand Accu64 test from a cold start in a chosen sound model and keep its raw packet. RESEARCH.
    python scripts/cm_scope.py <dll tag: cm|ax|n64headless name> <ai knob> <test id> <hex parameter> <out.bin> [k:v ...]
Accu64's own cold selector is used: a 16-byte record at the end of a private ROM copy (tools/scope_mailbox.py in its repository).
The result stands in RDRAM at 0x25FFC0 (header) and 0x260000 (packet)."""
import ctypes as C, json, pathlib, struct, sys, time, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
tag, ai, tid, par, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4], 16), pathlib.Path(sys.argv[5])
n64.DLL = ROOT / f"external/n64headless_{tag}/libn64.dll"
src = ROOT / "external/accu64/accu64.z64"
rom = src.read_bytes()
assert rom[-16:-8] == struct.pack(">4sI", b"ASCF", 1), rom[-16:]
mine = ROOT / f"external/cm_accu/s_{tid}_{par:x}.z64"
data = rom[:-16] + struct.pack(">4sIII", b"ASCF", 1, tid, par)
if not mine.exists() or mine.read_bytes() != data:
    mine.write_bytes(data)
m = n64.N64(rom=mine, recompiler=False, expansion=True)
m.d.n64_rob_knob(C.c_int(3), C.c_longlong(ai))
for kv in sys.argv[6:] + (["7:1"] if tag == "cm" else []):
    k, v = map(int, kv.split(":"))
    m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
t = time.time()
H = struct.Struct(">4s15I")
for i in range(6000):
    m.frame()
    if i % 10 == 9:
        h = H.unpack(m.rdram(0x25FFC0, 64))
        if h[0] == b"ASMB" and (h[5] or h[2]):
            raw = m.rdram(0x260000, h[5]) if h[5] else b""
            if h[2] or zlib.crc32(raw) == h[6]:
                break
else:
    sys.exit(f"{tid} {par:x}: no packet after {m.vi} frames")
out.write_bytes(raw)
print(json.dumps(dict(tag=tag, ai=ai, extra=sys.argv[6:], id=h[3], par=f"{h[4]:x}", status=h[2], size=h[5], magic=raw[:4].decode("latin1"),
                      result=[f"{x:x}" for x in h[8:12]], vi=m.vi, s=round(time.time() - t))), flush=True)
