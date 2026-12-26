"""S-13: input-only trace of Mario from the derail to the exit (reads only).
    python scripts/de_trace.py <list.json> <from vi> <to vi> <out.pkl for the state>"""
from de_lib import *
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
e = movie(sys.argv[1]); m = N64(); m.movie(e + [0] * 3000); m.frame(int(sys.argv[2])); s = m.save()
pickle.dump((s, e), open(O / sys.argv[4], "wb")); last = None
while m.vi < int(sys.argv[3]):
    m.frame(); t = m.u32(T)
    if t == last: continue
    last = t; f = m.u32(G + 0x68)
    p = m.polls; i = e[p - 1] if p - 1 < len(e) else 0
    print(m.vi, p, f"{i:08x}", "act", hex(m.u32(G + 12)), "arg", m.u32(G + 0x1C), "pos", [round(m.f32(G + a)) for a in (0x3C, 0x40, 0x44)], "vel", round(m.f32(G + 0x4C), 1), round(m.f32(G + 0x54), 1),
          "floor", hex(f), "fh", round(m.f32(G + 0x70)), "ftype", hex(m.u16(f)) if f else None, "op", m.u16(0x8033B252), "tmr", m.s16(0x8033B254), "lv", m.s16(LV), "file", m.s16(FILE), "dbg", m.u8(0x8032D58C), flush=True)
