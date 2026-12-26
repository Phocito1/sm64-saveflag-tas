"""Read-only: replay runs/seq/erase.json from power-on; a clean copy without the last A press is the control. No writes.
    python verify/novel_erase.py [ctl]"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import n64
if "vk" in sys.argv: n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"
e = json.load(open("runs/seq/erase.json"))
if "ctl" in sys.argv:
    i = max(k for k, v in enumerate(e) if v & 0x80000000)
    while e[i] & 0x80000000: e[i] = 0; i -= 1
m = n64.N64(); m.movie(e + [0] * 300); last = still = 0
while m.polls < len(e) + 150 and still < 300:
    m.frame(); still = still + 1 if m.polls == last else 0; last = m.polls
t = m.u32(n64.sym("__osFaultedThread"))
print(sys.argv[1:], "polls", m.polls, "of", len(e), "stopped" if still >= 300 else "alive", f"cause {m.u32(t+0x120)>>2&31} bad {m.u32(t+0x124):08x} pc {m.u32(t+0x11c):08x}" if t else "no fault", "ram0", m.rdram(0, 32).hex())
