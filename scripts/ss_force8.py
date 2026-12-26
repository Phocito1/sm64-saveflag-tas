"""S-11, RESEARCH ONLY (forced write, L2): does the write itself stop the game in ii8? Takes lists that derail and SURVIVE in ii8 without it and stores the 32 bytes of real hits in the frame of the first derailed task."""
import ctypes, glob, json, n64, sys
from n64 import sym, ROOT
O = ROOT / "runs/ss"; n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; F, T = sym("gCurrSaveFileNum"), sym("gGlobalTimer")
m = n64.N64(recompiler=False); m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset(); S = None
D = [("none", 0, None)]; seen = set()
for g in sorted(glob.glob(str(O / "hits.*.jsonl"))):
    for l in open(g):
        j = json.loads(l)
        if j.get("mode") != "ii8" or "ram" not in j: continue
        b = bytes.fromhex(j["ram"]); a = int(j["writes"][0][0], 16)
        if (j["pic"], j["st"]) in seen or len(D) > 13: continue
        seen.add((j["pic"], j["st"])); D.append((j["pic"] + " " + j["st"], a, b[a - 0x32D580:a - 0x32D580 + 32]))
for k in ("1e8b4019", "70b9cd64"):
    e = [int(v, 16) for v in json.load(open(O / "chk" / f"{k}.json"))["input"]]
    if S is None:
        m.movie(e)
        while m.polls < 2235: m.frame()
        S = m.save()
    m.load(S); m.d.n64_rob_reset(); m.movie(e + [0x00100000] * 4000); m.frame(4978 - m.vi); st = m.save(); print(k, "at", m.vi, m.polls, flush=True)
    for name, a, b in D:
        for at in (1, 2):
            m.load(st); m.d.n64_rob_reset(); m.movie(e + [0x00100000] * 4000); m.frame(at)
            if b:
                for i in range(0, len(b), 4): m.w32(0x80000000 | a + i, int.from_bytes(b[i:i + 4], "big"))
            sel = None; last, since = m.u32(T), m.vi
            while m.vi < 5320 and m.vi - since < 40:
                m.frame(2); t = m.u32(T); sel = sel or (m.vi if m.s16(F) == 4 else None)
                if t != last: last, since = t, m.vi
            print("  ", k, "data", name, hex(a), "at VI", 4978 + at, "byte", b and b[0x32D58C - a], "select", sel, "alive", m.vi - since < 40, "until", m.vi, flush=True)
            if not b: break
