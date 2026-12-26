"""S-13, RESEARCH ONLY (forced write, L2): one write that sets the debug byte AND switches the audio tasks off (sAudioEnabled = 0). Does it save plays that otherwise STOP in ii8?
Takes S-11's ii8 state hits (their own real derail; all of them stop because a later audio task hangs), and in the VI of the first derailed task puts a real block over 0x32D570 / 0x32D578 (RDRAM only, like the RSP).
Controls: none = the play as it is, aud = only the byte sAudioEnabled cleared, dbg = a block at 0x32D588 without the mute.
    python scripts/de_mute8.py <seconds> <k> <n>       -> runs/de/mute8.<k>.jsonl"""
import ctypes
from de_lib import *
secs, k, nn = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
def load(s): m.load(s); m.d.n64_rob_reset()
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset()
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53; HEAD = [int(v, 16) for v in (PB["input"] + ["00000000"] * 60)[:HN]]
m.movie(HEAD)
while m.polls < HN - 2: m.frame()
S0 = m.save(); H = collections.defaultdict(list); seen = set()
for g in sorted((ROOT / "runs/ss").glob("hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j.get("mode") == "ii8" and "tail" in j and "cpu" in j and tuple(j["tail"]) not in seen: seen.add(tuple(j["tail"])); H[j["pic"]].append(j)
pics = sorted(p for p in H if p != "6af60ad8"); jobs = [(p, i) for i in range(4) for p in pics if i < len(H[p])][k::nn]
mute = json.load(open(O / "mute.32.json")); by = {a: [d for b, d in mute if b == a] for a in (0x32D570, 0x32D578)}; pool = json.load(open(ROOT / "runs/bs/pool.json"))
z = "00" * 8; by["578z"] = [d for d in by[0x32D578] if d[:8] == "00000000"]; print("start", m.vi, {p: len(v) for p, v in H.items()}, {str(a): len(v) for a, v in by.items()}, flush=True)
rng = random.Random(1310 + k); out = open(O / f"mute8.{k}.jsonl", "a"); T0 = time.time(); tally = collections.Counter()
def play(st, e, kind, a, d, at):
    load(st); m.movie(e); m.frame(at)
    if kind == "aud": m.w32(0xA0000000 | 0x32D57C, 0)
    elif d: force(m, a, bytes.fromhex(d))
    sel = None; last, since = m.u32(T), m.vi
    while m.vi < 5230 and m.vi - since < 45:
        m.frame(2); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None)
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 14: break
    ok = m.vi - since < 45; r = ("select" if sel else "no select") + (" alive" if ok else " stops"); tally[kind, r] += 1
    out.write(json.dumps(dict(pic=p, i=i, kind=kind, a=a and hex(a), d=d, at=at, r=r, sel=sel, vi=m.vi, aud=m.u8(0x8032D57C), dbg=m.u8(0x8032D58C), fault=hex(m.u32(sym("__osFaultedThread"))))) + "\n"); out.flush()
for p, i in jobs:
    e = HEAD + [int(v, 16) for v in H[p][i]["tail"]] + [0x00100000] * 3000; first = H[p][i]["first"]; load(S0); m.movie(e)
    while m.vi < first - 1: m.frame()
    st = m.save(); play(st, e, "none", None, None, 1)
    for at in (1, 2): play(st, e, "aud", None, None, at)
    for _ in range(4): play(st, e, "dbg", 0x32D588, rng.choice(pool), 1)
    for kind, a, q in (("mute570", 0x32D570, by[0x32D570]), ("mute578", 0x32D578, by[0x32D578]), ("mute578z", 0x32D578, by["578z"])):
        for _ in range(8): play(st, e, kind, a, rng.choice(q), 1)
    print(p, i, round(time.time() - T0), {" / ".join(x): v for x, v in sorted(tally.items())}, flush=True)
    if time.time() - T0 > secs: break
print("RESULT", {" / ".join(x): v for x, v in sorted(tally.items())})
