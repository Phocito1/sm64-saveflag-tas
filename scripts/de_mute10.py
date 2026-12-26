"""S-13, RESEARCH ONLY (forced write, L2): like de_mute8.py but at honest moments. ii8, a play of S-11 that derails, writes over the debug byte and then STOPS. A real block that also clears sAudioEnabled is stored
to RDRAM while the first derailed audio task runs (at a call of one of some CPU functions; "own" = the first such call after the play's own junk write is in the DMA log).
Does the CPU see the zero (cache), are the later audio tasks skipped, does the game live, does the stage select open?
    python scripts/de_mute10.py <seconds> <k>       -> runs/de/mute10.<k>.jsonl      k picks the play"""
import ctypes
from de_lib import *
secs, k = float(sys.argv[1]), int(sys.argv[2]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
def load(s): m.load(s); m.d.n64_rob_reset()
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset()
PICK = [("21930134", 0), ("3e4f4f0b", 0), ("d8937cd4", 0), ("75056843", 0), ("32db7a53", 0), ("21930134", 5), ("3e4f4f0b", 5), ("d8937cd4", 40)]; pic, idx = PICK[k % len(PICK)]
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53; HEAD = [int(v, 16) for v in (PB["input"] + ["00000000"] * 60)[:HN]]; H = []; seen = set()
for g in sorted((ROOT / "runs/ss").glob("hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j.get("mode") == "ii8" and j["pic"] == pic and "tail" in j and "cpu" in j and tuple(j["tail"]) not in seen: seen.add(tuple(j["tail"])); H.append(j)
j = H[min(idx, len(H) - 1)]; e = HEAD + [int(v, 16) for v in j["tail"]] + [0x00100000] * 3000; first = j["first"]; own = int(j["writes"][0][0], 16)
pk = O / f"stop8.{pic}.{min(idx, len(H) - 1)}.pkl"
if pk.exists(): st = pickle.load(open(pk, "rb"))[0]
else:
    m.movie(e)
    while m.vi < first - 2: m.frame()
    st = m.save(); pickle.dump((st, e, first), open(pk, "wb"))
HOOKS = [sym(s) for s in ("find_floor_from_list", "alloc_display_list", "mtxf_mul", "note_set_vel_pan_reverb", "cur_obj_update", "geo_process_node_and_siblings", "find_wall_collisions", "sins", "osRecvMesg", "osSendMesg", "sequence_channel_process_script", "vec3f_copy", "__osDisableInt") if s in n64.symbols()]
ACT, AUD, AU, DB = 0x8032D568, 0x8032D56C, 0x32D57C, 0x32D58C
rd = lambda a: struct.unpack(">I", m.rdram(a & 0x7FFFFC, 4))[0]
def dirty(a): a &= ~15; return [m.u32(0x80000000 | a + 4 * i) for i in range(4)] != [rd(a + 4 * i) for i in range(4)]
def play(moment, w):
    """moment: number of the hook call inside the first derailed task, or 'own'. w: list of (address, bytes)"""
    m.on_cpu([], None); load(st); m.movie(e); m.dma_log(True); q = dict(n=0, on=None, own=False, done=None, ownat=None)
    def hook(pc):
        for x in m.dma_log(True):
            if x[4] and q["on"] is None: q["on"] = x[7]
            if x[0] and q["on"] is not None and abs(x[1] - own) < 64: q["own"] = True
        if q["on"] is None or m.u32(ACT) != m.u32(AUD) or not m.u32(ACT): return
        q["n"] += 1
        if q["own"] and q["ownat"] is None: q["ownat"] = q["n"]
        if q["done"] is None and w is not None and (q["own"] if moment == "own" else q["n"] > moment):
            q["done"] = (m.vi, q["n"], dirty(AU), dirty(DB))
            for a, d in w: force(m, a, d)
    m.on_cpu(HOOKS, hook)
    while m.vi < first + 1: m.frame()
    m.on_cpu([], None); return q
q = play(0, None); N1 = q["n"]; print("start", pic, idx, "own write", hex(own), "first", first, "hook calls in task 1:", N1, "own write seen at call", q["ownat"], flush=True)
mute = json.load(open(O / "mute.32.json")); by = {a: [d for b, d in mute if b == a] for a in (0x32D570, 0x32D578)}; by["578z"] = [d for d in by[0x32D578] if d[:8] == "00000000"]
rng = random.Random(1320 + k); out = open(O / f"mute10.{k}.jsonl", "a"); T0 = time.time(); tally = collections.Counter(); n = 0
KINDS = ("null", "aud", "aud+dbg", "mute578z", "mute578", "mute570")
while time.time() - T0 < secs:
    kind = KINDS[n % len(KINDS)]; at = "own" if n // len(KINDS) % 3 == 0 else rng.randrange(max(N1, 1)); n += 1
    if kind == "null": w = [(0x38F800, bytes(32))]
    elif kind == "aud": w = [(AU, bytes(4))]
    elif kind == "aud+dbg": w = [(AU, bytes(4)), (DB, b"\xAB\0\0\0")]
    else: key = {"mute578z": "578z", "mute578": 0x32D578, "mute570": 0x32D570}[kind]; w = [(0x32D570 if kind == "mute570" else 0x32D578, bytes.fromhex(rng.choice(by[key])))]
    q = play(at, w)
    if not q["done"]: tally[kind, "not placed"] += 1; continue
    au = m.u8(0x80000000 | AU); db = m.u8(0x80000000 | DB); sel = None; last, since = m.u32(T), m.vi
    while m.vi < 5230 and m.vi - since < 45:
        m.frame(2); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None)
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 14: break
    ok = m.vi - since < 45; r = ("select" if sel else "no select") + (" alive" if ok else " stops"); tally[kind, "audio seen off" if not au else "audio still on", r] += 1
    out.write(json.dumps(dict(pic=pic, idx=idx, kind=kind, at=at, done=q["done"], aud=au, dbg=db, r=r, sel=sel, vi=m.vi, fault=hex(m.u32(sym("__osFaultedThread"))), w=[(hex(a), d.hex()) for a, d in w])) + "\n"); out.flush()
    if n % 12 == 0: print(round(time.time() - T0), {" / ".join(x): v for x, v in sorted(tally.items())}, flush=True)
print("RESULT", {" / ".join(x): v for x, v in sorted(tally.items())})
