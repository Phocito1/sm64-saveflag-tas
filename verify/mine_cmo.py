"""Main session's own replay in the S-16 sound model, separate from cm_play.py. Fresh machine, power-on, controller input only.
    python verify/mine_cm.py <movie.json> <out.txt> <phase> [stereo]
stereo: same input with the headset choice removed is not made here; pass a stereo file instead."""
import ctypes as C, hashlib, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "scripts"))
import n64
n64.DLL = R / "external/n64headless_cmo/libn64.dll"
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


for n in dir(m):
    if n in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
        setattr(m, n, no)
m.movie(e)
S = n64.sym
out = open(sys.argv[2], "w")
print("movie sha1", hashlib.sha1(raw).hexdigest(), "dll sha256", hashlib.sha256(n64.DLL.read_bytes()).hexdigest()[:16], "phase", sys.argv[3], "last poll", last, file=out, flush=True)
old, done, cred = None, None, None
while m.vi < 14500:
    m.frame()
    now = (m.s16(S("gCurrLevelNum")), f"{m.u32(0x80207708):08x}", m.u32(S("gMarioStates") + 12) == 0x1909, m.u32(S("gCurrCreditsEntry")) != 0, m.s16(S("gMarioStates") + 0xAA))
    if now != old:
        print(f"vi {m.vi} poll {m.polls} level {now[0]} flags {now[1]} grandstar {now[2]} credits {now[3]} stars {now[4]}", file=out, flush=True)
        old = now
    if done is None and m.polls >= last:
        done = m.vi
        print(f"vi {m.vi} poll {m.polls} last input", file=out, flush=True)
    if now[3] and cred is None:
        cred = m.vi
    if cred and m.vi > cred + 300 or m.vi > 5600 and m.polls < 2500:
        break
print(f"end vi {m.vi} poll {m.polls}", file=out, flush=True)
