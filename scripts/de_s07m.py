"""S-13, RESEARCH ONLY (forced write, L2): S-07's fast exit in ii8 together with a real block that switches the audio tasks off and sets the debug byte (start 0x32D578, runs/de/mute.32.json).
The block is stored at the first handle_sp_complete after the first oversized DMA, that is when the first derailed task ends. Plays whose first task never ends cannot be saved ("no end").
When the stage select opens, stage 25 is chosen with input. Does the game live, and when does the select / the ending start?
    python scripts/de_s07m.py <seconds>      -> runs/de/s07m.jsonl"""
import ctypes, glob
from de_lib import *
import de_sweep as D
secs = float(sys.argv[1]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
def load(s): m.load(s); m.d.n64_rob_reset()
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset(); L = {}
for g in sorted(glob.glob(str(ROOT / "runs/s07/rate/*.json"))) + [str(ROOT / "runs/s07/exit_best.json"), str(ROOT / "runs/s07/exit_12.json")]:
    j = json.load(open(g)); L[g.replace("\\", "/").split("/")[-1][:-5]] = [int(v, 16) if isinstance(v, str) else v for v in (j["input"] if isinstance(j, dict) else j)]
names = list(L); com = 2239; m.movie(L[names[0]])
while m.polls < com - 2: m.frame()
S = m.save(); print("state", m.vi, m.polls, flush=True); HK = [sym("handle_sp_complete"), sym("osSendMesg"), sym("osRecvMesg")]
by = [d for a, d in json.load(open(O / "mute.32.json")) if a == 0x32D578]; rng = random.Random(1350); out = open(O / "s07m.jsonl", "a"); T0 = time.time(); c = collections.Counter(); n = 0
while time.time() - T0 < secs:
    name = names[n // 2 % len(names)]; block = n % 2 == 0; n += 1; e = L[name]; load(S); m.movie(e + [0] * 4000)
    while m.vi < 4985: m.frame()
    m.dma_log(True); q = dict(on=None, done=None); d = rng.choice(by)
    def hook(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            if x[4] and q["on"] is None: q["on"] = (m.vi, x[7])
        if q["on"] and pc & 0xFFFFFFFF == HK[0]:
            q["done"] = m.vi
            if block: force(m, 0x32D578, bytes.fromhex(d))
    m.on_cpu(HK, hook)
    while m.vi < 5015 and not q["done"]: m.frame()
    m.on_cpu([], None); sel = cas = None; last, since = m.u32(T), m.vi; aud = None
    while m.vi < 5200 and m.vi - since < 45:
        m.frame(); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None); cas = cas or (m.vi if m.s16(LV) == 16 else None); aud = m.u8(0x8032D57C)
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 14: break
    ok = m.vi - since < 45; r = ("select" if sel else "castle" if cas else "nothing") + (" alive" if ok else " stops"); w = "no big DMA" if not q["on"] else "task 1 never ends" if not q["done"] else "block" if block else "control"
    c[w, r] += 1; out.write(json.dumps(dict(name=name, block=block, on=q["on"], done=q["done"], sel=sel, castle=cas, r=r, aud=aud, d=d, fault=hex(m.u32(D.FAULT)), vi=m.vi)) + "\n"); out.flush(); print(name, w, q, r, sel, cas, flush=True)
print("RESULT", {" / ".join(k): v for k, v in c.items()})
