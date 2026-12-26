"""S-13, RESEARCH ONLY (forced write, L2): one real 32-byte block at the very moment of the play's own junk write (first CPU call after that DMA is in the log, no matter which task runs).
ii8, plays of S-11 that derail, set the debug byte and then always STOP. The block replaces the own write: it also clears sAudioEnabled, so the later audio tasks should not run.
    python scripts/de_mute11.py <seconds> <pic.idx of runs/de/stop8.*.pkl> <seed>       -> runs/de/mute11.<pic.idx>.<seed>.jsonl"""
import ctypes
from de_lib import *
secs, tag, seed = float(sys.argv[1]), sys.argv[2], int(sys.argv[3]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); st, e, first = pickle.load(open(O / f"stop8.{tag}.pkl", "rb"))
HOOKS = [sym(s) for s in ("osRecvMesg", "osSendMesg", "__osDisableInt", "handle_sp_complete", "sequence_channel_process_script", "cur_obj_update")]; AU, DB, FT = 0x8032D57C, 0x8032D58C, sym("__osFaultedThread")
def play(w):
    m.on_cpu([], None); m.load(st); m.d.n64_rob_reset(); m.movie(e); m.dma_log(True); q = dict(on=False, done=None, write=None)
    def hook(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            q["on"] |= bool(x[4])
            if x[0] and q["on"] and 0x32D000 <= x[1] < 0x32E000: q["write"] = (hex(x[1]), x[3] + 8)
        if q["write"]:
            old = m.rdram(0x32D560, 0x50); q["done"] = (m.vi, hex(pc & 0xFFFFFFFF))
            if w:
                a = int(q["write"][0], 16); m.d.n64_w32(0xA0000000 | 0x32D560, struct.unpack(">I", old[:4])[0])
                if w[0] != "keep": force(m, a, ZERO[a]); force(m, w[0], w[1])              # take the own write back (value before the derail), then the new block
    m.on_cpu(HOOKS, hook)
    while m.vi < first + 1 and not q["done"]: m.frame()
    m.on_cpu([], None); sel = None; last, since = m.u32(T), m.vi; seen = []; au1 = None
    while m.vi < 5230 and m.vi - since < 45:
        m.frame(); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None); v = (m.u8(AU), m.u8(DB) != 0)
        if not seen or seen[-1][1:] != v: seen.append((m.vi, *v))
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 14: break
    ok = m.vi - since < 45; return dict(done=q["done"], own=q["write"], r=("select" if sel else "no select") + (" alive" if ok else " stops"), sel=sel, vi=m.vi, seen=seen[:6], fault=hex(m.u32(FT)))
m.load(st); base = m.rdram(0x32D560, 0x60); ZERO = {a: base[a - 0x32D560:a - 0x32D560 + 32] for a in range(0x32D560, 0x32D5A0, 8)}
mute = json.load(open(O / "mute.32.json")); by = {a: [d for b, d in mute if b == a] for a in (0x32D570, 0x32D578)}; pool = json.load(open(ROOT / "runs/bs/pool.json"))
rng = random.Random(1340 + seed); out = open(O / f"mute11.{tag}.{seed}.jsonl", "a"); T0 = time.time(); tally = collections.Counter(); n = 0
while time.time() - T0 < secs:
    kind = "as it is" if n == 0 else "own write taken back" if n == 1 else ("578", "578", "578", "570", "588 debug only")[n % 5]; n += 1
    if kind == "as it is": w = None
    elif kind == "own write taken back": w = (0x38F800, bytes(32))
    elif kind == "588 debug only": w = (0x32D588, bytes.fromhex(rng.choice(pool)))
    else: a = 0x32D000 | int(kind, 16); w = (a, bytes.fromhex(rng.choice(by[a])))
    r = play(w); tally[kind, r["r"]] += 1; out.write(json.dumps(dict(tag=tag, kind=kind, a=w and hex(w[0]), d=w and w[1].hex(), **r)) + "\n"); out.flush()
    print(round(time.time() - T0), kind, r["r"], r["seen"], r["done"], r["own"], r["fault"], flush=True)
print("RESULT", {" / ".join(x): v for x, v in sorted(tally.items())})
