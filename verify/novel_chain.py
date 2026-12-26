"""L2 (forced junk in the save flags, and Mario MOVED to the castle door after the level change; everything before that is input only from power-on).
Question: after a REAL derail that the game survives, with junk written to the save flags right after it, is the game still healthy enough to use them?
survivor movie k -> derail -> (junk | nothing) -> warp floor -> Castle Grounds -> [moved to the front door] -> lobby -> upstairs key door.
    python verify/novel_chain.py <log> <first k> <last k> <modes: none,junk,ctl>        real pictures. 5th argument po = plain power-on.  ctl = same input without the last 12 polls of the tail (R only)"""
import json, math, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import n64
n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"
import m64lib
from n64 import A, N64, R, pad, sym
out = open(sys.argv[1], "a"); head = m64lib.headset()[:2249]
surv = [json.loads(l) for l in open("runs/rsp_vc_survivors.jsonl")]
LV, AR, T, M, SV = (sym(x) for x in ("gCurrLevelNum", "gCurrAreaIndex", "gGlobalTimer", "gMarioStates", "gSaveBuffer"))
m = N64(); base = None
def tov(x): return int(x, 16) if isinstance(x, str) else x
def P(): return [m.f32(M + 0x3C + 4 * i) for i in range(3)]
def where(): return (m.s16(LV), m.s16(AR))
class Dead(Exception): pass
def step(b=0, x=0, y=0):
    p = m.polls; m.pad(b, x, y)
    for _ in range(300):
        m.frame()
        if m.polls != p: return
    raise Dead(f"no poll for 300 VIs in {where()} at vi {m.vi} act {m.u32(M+12):08x}")
def walk(x, z, stop, limit=500, mash=False):
    for i in range(limit):
        if stop(): return True
        a = math.atan2(x - m.f32(M + 0x3C), z - m.f32(M + 0x44)) - m.s16(m.u32(m.u32(M + 0x90) + 0x24) + 2) * math.pi / 32768
        step(A if mash and i % 4 == 0 else 0, round(80 * math.sin(a)), round(-80 * math.cos(a)))
    return False
def settle(lim=400):
    for i in range(lim):
        if m.u32(M + 12) & 0x0C000000 == 0x0C000000 : return
        step(A if i % 6 == 0 else 0)
for k in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
    tail = [tov(v) for v in surv[k]["tail"]]
    for mode in sys.argv[4].split(","):
        if base is None:
            if len(sys.argv) > 5: m.movie(head + tail)   # "po": one mode per process, plain power-on, no state load
            else: m.movie(head + [0] * 10)
            while m.polls < 2240: m.frame()
            base = m.save() if len(sys.argv) < 6 else 1
        if base != 1: m.load(base)
        t2 = tail if mode != "ctl" else tail[:-12] + [R << 16] * 12
        e = head + t2; m.movie(e + [R << 16] * 900); m.dma_log(True); odd = 0; end = None; fr = last = 0; dvi = None
        while m.polls < len(e) + 12 and fr < 200:
            m.frame(); n = sum(1 for d in m.dma_log(True) if d[4]); odd += n; dvi = dvi or (m.vi if n else None)
            t = m.u32(T); fr = fr + 1 if t == last else 0; last = t
        note = f"k {k} {mode}: derail DMAs {odd} at vi {dvi}, act {m.u32(M+12):08x} pause-exit allowed {bool(m.u32(M+12) >> 27 & 1)}"
        try:
            if fr >= 200: raise Dead("frozen after derail")
            if mode == "junk":
                rnd = random.Random(1000 + k); b = bytearray(rnd.randbytes(32)); b[0x0B if True else 0] |= 0x20  # start 0x207700, key-2 bit always set
                for i in range(0, 32, 4): m.w32(0xA0207700 + i, int.from_bytes(b[i:i + 4], "big"))
            while where() != (16, 1) and fr < 400:
                m.frame(); t = m.u32(T); fr = fr + 1 if t == last else 0; last = t
            if fr >= 400: raise Dead(f"stuck before the grounds {where()}")
            g = m.vi, m.polls; m.dma_log(False)
            for _ in range(60): step(R)
            note += f" | grounds vi {g[0]} poll {g[1]}, pos after 60 polls {[round(q) for q in P()]}"
            for a, v in zip((0x3C, 0x40, 0x44), (-76.0, 850.0, -2500.0)): m.wf32(M + a, v)
            m.w32(M + 12, 0x0100088C); m.wf32(M + 0x54, 0.0)
            ok = walk(-76, -3600, lambda: where()[0] == 6)
            note += f" | moved, lobby {ok} vi {m.vi} poll {m.polls}"
            if ok:
                for _ in range(40): step()
                settle(); walk(-1024, 250, lambda: m.f32(M + 0x44) < 300 and abs(m.f32(M + 0x3C) + 1024) < 150)
                r = walk(-1024, -1100, lambda: where()[1] == 2 or m.u32(M + 12) in (0x20001305,) , 300)
                for _ in range(400):
                    if where()[1] == 2: break
                    step()
                note += f" | door -> {where()} act {m.u32(M+12):08x} poll {m.polls} flags {m.u32(SV+8):08x}"
                for _ in range(200): step()
                note += f" | alive 200 polls later, vi {m.vi}"
        except Dead as x: note += f" | DEAD {x}"
        print(note, file=out, flush=True)



