"""Skeptic review of S-01, S-02, S-03: play one input list from POWER-ON, own code. The library is wrapped in a WHITELIST: only init, frame, the controller
list and read-only calls can be called at all, so no RAM write, register write, hook or state is possible.
    python verify/sp_review_play.py <out.json> <movie.json> [watch=5200] [stereo] [set=2311:00140000,..] [opt=interp|cpuinterp|rspinterp|expansion|plain] [dll=path knobs=j:4000,s:1] [shot=prefix]
<movie.json> has "input" (whole list) or "tail" (behind the headset menu + 1 Key movie, 2249 polls). stereo = only menu polls 151..181 changed.
Whole lists are played to 400 video frames after the credits start. Tails: <watch> video frames after the first long DMA.
Entry p in set= is the value the game gets when the poll counter becomes p."""
import ctypes
import hashlib
import json
import pathlib
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402
import m64lib  # noqa: E402

n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
out, src = sys.argv[1:3]
o = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[3:])
opt, watch = o.get("opt", ""), int(o.get("watch", 5200))
if opt == "plain":
    n64.DLL = ROOT / "external/n64headless/libn64.dll"
if "dll" in o:
    n64.DLL = ROOT / o["dll"]
rom = ROOT / "roms/baserom.us.z64"
sha = hashlib.sha1(rom.read_bytes()).hexdigest()
assert sha == "9bef1128717f958171a4afac3ed78ee2bb4e86ce", sha

j = json.load(open(src))
full = "input" in j
if full:
    e = [int(v, 16) for v in j["input"]]
else:
    e = m64lib.headset()[:2249] + [int(v, 16) for v in j["tail"]]
if "stereo" in o:
    from pair_verify import entries
    s = entries([], "stereo12")
    assert e[:151] == s[:151]
    e[151:182] = s[151:182]
n = len(e)
last_input = max(i for i, v in enumerate(e) if v) + 1
# lint: only bits a controller can send
lint = dict(polls=n, over32=sum(v >> 32 != 0 for v in e), unused_bits=sum(v >> 16 & 0xC0 != 0 for v in e), opposite_dpad=sum((v >> 24 & 3) == 3 or (v >> 26 & 3) == 3 for v in e),
            lr_start=sum(v & 0x10300000 == 0x10300000 for v in e), keys=sorted(k for k in j if k != "input"))
for q in filter(None, o.get("set", "").split(",")):
    p, v = q.split(":")
    e[int(p) - 1] = int(v, 16)
play = e + ([0] * 3000 if full else [0x00100000] * 9000)

m = n64.N64(rom=rom, recompiler=opt != "interp", expansion=opt == "expansion")
if opt in ("cpuinterp", "rspinterp"):
    m.recompiler(opt != "cpuinterp", opt != "rspinterp")
if "knobs" in o:
    for q in o["knobs"].split(","):
        k, v = q.split(":")
        m.d.n64_rob_knob(ctypes.c_int({"j": 0, "p": 1, "s": 2, "a": 3}[k]), ctypes.c_longlong(int(v)))


class ReadOnly:
    OK = {"n64_frame", "n64_movie", "n64_polls", "n64_r32", "n64_r16", "n64_r8", "n64_read", "n64_read_rdram", "n64_dma_count", "n64_dma_get", "n64_dma_log", "n64_image"}

    def __init__(self, d):
        self.__dict__["_d"], self.__dict__["used"] = d, set()

    def __getattr__(self, k):
        if k not in self.OK:
            raise RuntimeError("blocked call " + k)
        self.used.add(k)
        return getattr(self._d, k)


m.d = ReadOnly(m.d)
m.movie(play)
T, G, LV, AR, CR = map(n64.sym, ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry"))
last, since, first, lvl, star, cred, linput = -1, 0, None, None, None, None, None
stops, levels, flags, tasks, recent, shots, pic, fb = [], [], [], {}, {}, {}, None, b""
t0 = time.time()
log_on = False


def shoot(tag):
    w, h, px = m.image()
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
    from rsp_vk import png
    png(f"{o['shot']}_{tag}.png", w, h, bytes(rgb))


while m.vi < 24000:
    if not log_on and m.polls >= 2200:
        m.dma_log(True)
        log_on = True
    if log_on and not first:
        fb = m.rdram(0x3B5000 + 640 * 158, 640 * 38)
    m.frame()
    if log_on:
        for x in m.dma_log(True):
            r = recent.setdefault(x[7], [])
            if len(r) < 4000:
                r.append(x)
            if x[4]:
                q = tasks.setdefault(x[7], dict(vi=m.vi, poll=m.polls, first=[hex(v) for v in x[1:5]], long=0))
                q["long"] += 1
                q["vi_end"] = m.vi
                if not first:
                    first, pic = m.vi, hashlib.md5(fb).hexdigest()[:8]
        for k in [k for k in recent if k < max(recent) - 8 and k not in tasks]:
            del recent[k]
        if first and m.vi > first + 1000 and len(tasks) == 0:
            break
    t, k, a, f = m.u32(T), (m.s16(LV), m.s16(AR)), m.u32(G + 12), m.rdram(0x2076F0, 0x50)
    if t != last:
        if m.vi - since >= 10 and m.vi > 1000:
            stops.append((since, m.vi - since))
        last, since = t, m.vi
    if k != lvl:
        lvl = k
        levels.append((*k, m.vi, m.polls))
        shots[m.vi + 60] = f"{k[0]}_{k[1]}_{m.vi}"
    if m.vi > 1000 and (not flags or flags[-1][1] != f.hex()):
        flags.append((m.vi, f.hex()))
    if a == 0x1909 and star is None:
        star = m.vi
        shots[m.vi + 120] = "grandstar"
    if linput is None and m.polls >= last_input:
        linput = m.vi
    if m.u32(CR) and cred is None:
        cred = m.vi
        shots[m.vi + 300] = "credits"
    if "shot" in o and m.vi in shots:
        shoot(shots[m.vi])
    if "quick" in o and (first and m.vi > first + 1000 or m.polls > 2420):
        break
    if full:
        if cred and m.vi > cred + 400 or cred is None and m.polls > n + 900 or m.vi - since > 6500 and m.vi > 1000:
            break
    elif first and m.vi > first + watch or first is None and m.polls > n + (1300 if "stereo" in o else 60) or first is None and m.vi - since > 600 and m.vi > 1000:
        break
# what each derailed task wrote: a normal audio task writes only into sound memory; list every write, long ones first
for k, q in tasks.items():
    w = [x for x in recent[k] if x[0]]
    q["writes"] = [[hex(x[1]), (x[3] & 0xFF8) + 8, x[4] + 1, x[5]] for x in w if not 0x1CE000 <= x[1] < 0x1FF000][:40]  # outside sound memory only
    q["reads"] = sum(1 for x in recent[k] if not x[0])
after = [s for s in stops if first and s[0] >= first - 2]
fw = m.u32(0x80207708)
block = m.rdram(0x207700, 0x38)
res = dict(name=pathlib.Path(out).stem, src=src, args=sys.argv[3:], rom=sha, sound=m.u8(n64.sym("gSoundMode")), last_input_poll=last_input, LAST_INPUT_VI=linput, GRAND_STAR_VI=star, CREDITS_VI=cred,
           derail=first, pic=pic, flagword=f"{fw:08x}", stars=sum(bin(block[12 + i] & 0x7F).count("1") for i in range(25)) + bin(fw >> 24 & 0x7F).count("1"),
           alive=m.vi - since < 40, still=m.vi - since, longest_after=max([s[1] for s in after] + [m.vi - since]) if first else None, stops_after=after[:12], ntasks=len(tasks), tasks=list(tasks.values())[:6],
           flags=[(v, h[:32], h[32:80]) for v, h in flags][:8], levels=levels, end_vi=m.vi, end_poll=m.polls, lint=lint, input_sha1=hashlib.sha1(b"".join(v.to_bytes(4, "big") for v in e)).hexdigest()[:12],
           calls=sorted(m.d.used), eeprom="blank", seconds=round(time.time() - t0))
pathlib.Path(out).write_text(json.dumps(res))
