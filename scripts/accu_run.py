"""Run the Accu64 hardware test ROM (homebrew, github.com/rcombs/Accu64) in one of our emulator settings and take pictures.
    python scripts/accu_run.py <rr|ri|ir|ii|ii8|rr8> <out prefix> <video frames> <picture every n frames> [start] [exp]
Research tool, says nothing about a run. n64headless_xr = the build with pictures and the audio length knob (a=2 counts AI_LENGTH in steps of 8)."""
import ctypes, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
from rsp_vk import png
n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"
ROM = ROOT / "external/accu64/accu64.z64"
SETS = dict(rr=(1, 1, 0), ri=(1, 0, 0), ir=(0, 1, 0), ii=(0, 0, 0), ii8=(0, 0, 2), rr8=(1, 1, 2))
name, pre, frames, every = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
c, r, a = SETS[name]
m = n64.N64(rom=ROM, recompiler=bool(c and r), expansion="exp" in sys.argv)
if c != r:
    m.recompiler(c, r)
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(a))
t = time.time()
old = None
for i in range(1, frames + 1):
    if "start" in sys.argv:
        m.pad(n64.START if 200 <= i < 206 else 0)
    m.frame()
    if i % every == 0:
        w, h, px = m.image()
        if w and h and px != old:
            rgb = bytearray(w * h * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
            png(f"{pre}_{i:06d}.png", w, h, bytes(rgb))
        print(i, w, h, "same" if px == old else "new", f"{time.time() - t:.0f} s", flush=True)
        old = px
