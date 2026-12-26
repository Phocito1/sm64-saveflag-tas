"""S-17: speed of the corrected cores, and is my build equal to external/n64headless_ax?  python scripts/cs_t0.py <plain|draw|ax> <knob> <vi>"""
import ctypes as C, hashlib, json, sys, time
import n64, rsp_vk
k, knob, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
n64.DLL = n64.ROOT / dict(plain="external/n64headless_cs/libn64.dll", draw="external/n64headless_cs_vk/libn64.dll", ax="external/n64headless_ax/libn64.dll")[k]
m = n64.N64(recompiler=False)
m.d.n64_rob_knob(C.c_int(3), C.c_longlong(knob))
m.movie([int(v, 16) for v in json.load(open("runs/library/saveflag_rf4.json"))["input"]])
t, h, IX, LN = time.time(), hashlib.md5(), n64.sym("gCurrAiBufferIndex"), n64.sym("gAiBufferLengths")
while m.vi < last:
    m.frame(); h.update(bytes([m.u32(IX)]) + m.read(LN, 6))
print(k, knob, "vi/s", round(last / (time.time() - t), 1), "polls", m.polls, h.hexdigest(), flush=True)