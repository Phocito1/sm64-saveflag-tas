"""S-19: pictures of a full file from power-on in the console model cm (controller input only).  python scripts/sr_shots.py <json> <prefix> <phase> <vi,vi,...>"""
import ctypes, json, struct, sys, zlib
import cm_play, n64
n64.DLL = n64.ROOT / "external/n64headless_cm/libn64.dll"
e = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]; m = n64.N64(recompiler=False); cm_play.setup(m, "cm", int(sys.argv[3])); m.d.n64_rob_knob(ctypes.c_int(6), ctypes.c_longlong(1)); m.movie(e + [0] * 4000)
ck = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
for v in map(int, sys.argv[4].split(",")):
    while m.vi < v: m.frame()
    w, h, px = m.image(); r = bytearray(w * h * 3); r[0::3], r[1::3], r[2::3] = px[2::4], px[1::4], px[0::4]
    open(f"{sys.argv[2]}_{v}.png", "wb").write(b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0)) + ck(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(r[3 * w * y:3 * w * (y + 1)]) for y in range(h)))) + ck(b"IEND", b"")); print("picture", v, "level", m.s16(n64.sym("gCurrLevelNum")), flush=True)
