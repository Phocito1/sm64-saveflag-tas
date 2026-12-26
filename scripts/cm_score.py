"""Run the whole Accu64 suite in external/n64headless_cm (S-16) and save its text report.
    python scripts/cm_score.py <ai knob> <rsp knob> <4|8 MB> <out.txt> [max frames] [max seconds]
Copy of scripts/accu_score.py:
    python scripts/accu_score.py <rr|ri|ir|ii> <ai knob 0-3> <4|8 MB> <out.txt> [max frames] [max seconds]
RESEARCH only: external/n64headless_accu is a private ares copy with a fix for a stuck SI busy flag (verify/accu_ares/patch.py).
AI knob: 0 as ares v148, 1 = length brought up to date on a read, 2 = length in steps of 8, 3 = both. ii with 2 is our "ii8". From 4 up the corrected sound model (verify/ax_ares/patch.py): 4 up to 8, 8 console period, 16 early beats."""
import ctypes as C, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
from rsp_vk import png
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"
name, ai, rspx, mb, out = "ii", int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), pathlib.Path(sys.argv[4])
frames = int(sys.argv[5]) if len(sys.argv) > 5 else 60000
secs = float(sys.argv[6]) if len(sys.argv) > 6 else 3000
c, r = name[0] == "r", name[1] == "r"
m = n64.N64(rom=ROOT / "external/accu64/accu64.z64", recompiler=c and r, expansion=mb == 8)
if c != r:
    m.recompiler(c, r)
m.d.n64_rob_knob(C.c_int(3), C.c_longlong(ai))
m.d.n64_rob_knob(C.c_int(5), C.c_longlong(rspx))
m.d.n64_isv.restype = C.c_uint32
t, at, lines = time.time(), 0, b""
f = out.open("wb")


def shot(tag):
    w, h, px = m.image()
    if w > 1 and h > 1:
        rgb = bytearray(w * h * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
        png(str(out.with_suffix("")) + f"_{tag}.png", w, h, bytes(rgb))


why = "frame limit"
last = 0
for i in range(1, frames + 1):
    m.frame()
    n = m.d.n64_isv(None, 0xFFFFFFFF, 0)
    if n > at:
        b = C.create_string_buffer(n - at)
        m.d.n64_isv(b, at, n - at)
        f.write(b.raw)
        f.flush()
        lines = (lines + b.raw)[-400:]
        at, last = n, i
        if b"ACCU64/1 END" in lines:
            why = "report complete"
            break
    if time.time() - t > secs:
        why = "time limit"
        break
m.frame(30)
shot("end")
print(f"{name} ai={ai} {mb} MB: {why}, frame {i}, {at} bytes of text (last at {last}), {time.time() - t:.0f} s", flush=True)
