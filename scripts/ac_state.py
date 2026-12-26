"""S-09: speed of the interpreter build and faithfulness of save states. Input only from power-on, then a state (L2). python scripts/ac_state.py <vk|rob|plain> <json> <poll of the state>
Compares the event times (rob build) and the audio task DMA logs of the plain continuation with those after a state load."""
import hashlib, json, sys, time
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64, m64lib
from n64 import sym
b, src, P = sys.argv[1], sys.argv[2], int(sys.argv[3])
n64.DLL = ROOT / dict(vk="external/n64headless_vk/libn64.dll", rob="external/n64headless_rob/libn64.dll", plain="external/n64headless/libn64.dll")[b]
j = json.load(open(ROOT / src))
e = m64lib.headset()[:2249] + [int(v, 16) for v in j["tail"]] + [0x00100000] * 400
m = n64.N64(recompiler=False)
t0 = time.time()
m.movie(e)
while m.polls < P: m.frame()
print("to poll", P, "vi", m.vi, round(time.time() - t0, 1), "s", flush=True)
def go():
    out = []
    if b == "rob": m.d.n64_rob_log(1)
    m.dma_log(True)
    t = time.time()
    while m.polls < len(e) - 400 + 3:
        m.frame()
        d = m.dma_log(True)
        ai = [m.u32(0xA4500004)] if 0 else []
        out.append((m.vi, m.polls, hashlib.md5(json.dumps([x[:6] for x in d]).encode()).hexdigest()[:8], [hex(x[1]) for x in d if x[4]][:2], f"{m.u32(0x80207708):08x}"))
    return out, time.time() - t
s = m.save()
if b == "rob":
    import ctypes as C
    m.d.n64_rob_time.restype = C.c_uint64
a, ta = go()
print("cont", len(a), "frames", round(ta, 2), "s", a[-3:])
for k in range(2):
    m.load(s)
    if b == "rob": m.d.n64_rob_reset()
    m.movie(e)
    c, tc = go()
    d = [i for i, (x, y) in enumerate(zip(a, c)) if x != y]
    print("state", len(c), round(tc, 2), "s", c[-3:], "first difference", d[:1], a[d[0]] if d else "", c[d[0]] if d else "")
