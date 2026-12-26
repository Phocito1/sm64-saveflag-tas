"""Play an .m64 itself from power-on, controller input only, and log every milestone until The End.
    python verify/play_m64.py <file.m64> <out.txt> <cm | rr | ii> [last vi]
cm = console sound model of S-16. rr = plain ares v148 with both recompilers. ii = plain ares with both interpreters."""
import ctypes as C, hashlib, pathlib, struct, sys
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "scripts"))
import n64
mode, stop = sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 31500
n64.DLL = R / ("external/n64headless_cm/libn64.dll" if mode == "cm" else "external/n64headless_vk/libn64.dll")
raw = pathlib.Path(sys.argv[1]).read_bytes()
assert raw[:4] == b"M64\x1a" and struct.unpack_from("<H", raw, 0x1C)[0] == 2
n = struct.unpack_from("<I", raw, 0x18)[0]
e = list(struct.unpack_from(f">{n}I", raw, 0x400))
last = max(i for i, v in enumerate(e) if v) + 1
rom = R / "roms/baserom.us.z64"
assert hashlib.sha1(rom.read_bytes()).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
m = n64.N64(rom=rom, recompiler=mode == "rr")
if mode == "cm":
    for k, v in ((3, 32), (4, 0), (5, 5)):
        m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))


def no(*a, **k):
    raise RuntimeError("blocked")


for f in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, f, no)
m.movie(e)
S, out, old, done, polls, pvi = n64.sym, open(sys.argv[2], "w"), None, 0, 0, 0
print("m64 sha1", hashlib.sha1(raw).hexdigest(), mode, "polls in file", n, "last input poll", last, file=out, flush=True)
end = None
while m.vi < stop:
    m.frame()
    now = (m.s16(S("gCurrLevelNum")), m.s16(S("gCurrAreaIndex")), f"{m.u32(0x80207708):08x}", m.u32(S("gMarioStates") + 12) == 0x1909, m.u32(S("gCurrCreditsEntry")) != 0)
    if now != old:
        print(f"vi {m.vi} poll {m.polls} level {now[0]}.{now[1]} flags {now[2]} grandstar {now[3]} credits {now[4]}", file=out, flush=True)
        old = now
    if not done and m.polls >= last:
        done = m.vi
        print(f"vi {m.vi} last input", file=out, flush=True)
    if m.polls != polls:
        polls, pvi = m.polls, m.vi
    if now[0] == 25 and end is None:
        end = m.vi
        print(f"vi {m.vi} THE END (level 25)", file=out, flush=True)
    if end and m.vi > end + 120 or done and not now[4] and m.vi > done + 2600 or polls > 200 and m.vi - pvi > 900 and not now[4]:
        break
print(f"end vi {m.vi} poll {m.polls}", file=out, flush=True)
