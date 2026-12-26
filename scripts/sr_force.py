"""S-19 step 1, RESEARCH ONLY (states and one forced 32-byte write, L2). Does the game live with the plain debug byte (block at 0x32D588) when the movement and sound are those of the cs track (S-17)?
Plays stored cs hits (runs/cs/hits.*) behind their head in cm with real pictures. The first derailed task's own write is left alone; at the first CPU call after it (or at that task's end) one real block of runs/bs/pool.json is stored.
    RF_HEAD=1.14 python scripts/sr_force.py <seconds> <seed> <setting cm0> [offset,offset]    -> runs/sr/force.<seed>.jsonl"""
import collections, glob, json, os, random, sys, time, zlib
os.environ.setdefault("RF_HEAD", "1.14")
import cs_lib as S
from cs_lib import F, L, n64, sym
D = n64.ROOT / "runs/sr"; secs, seed, st0 = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
R, T, FILE, AU, LV = S.R, sym("gGlobalTimer"), sym("gCurrSaveFileNum"), sym("sAudioEnabled"), sym("gCurrLevelNum")
HH, HEAD0 = F.H0, F.HEAD; STAND = 2188; rng = random.Random(f"sr{seed}"); t0 = time.time()
H, seen = [], set()
for g in sorted(glob.glob("runs/cs/hits.*.jsonl")):
    for i, l in enumerate(open(g)):
        j = json.loads(l)
        if j.get("head") != F.HTAG or tuple(j["tail"]) in seen: continue
        seen.add(tuple(j["tail"])); H.append((f"{g[-8:-6]}_{i}".strip("."), j))
print("plays behind head", F.HTAG, len(H), flush=True)
c = S.Con(st0, True); m = c.m; BD = {}
HOOKS = [sym(s) for s in ("osRecvMesg", "osSendMesg", "__osDisableInt", "handle_sp_complete", "sequence_channel_process_script", "cur_obj_update", "handle_vblank")]
bus = lambda a, d: [m.w32(0xA0000000 | a + i, int.from_bytes(d[i:i + 4], "big")) for i in range(0, len(d), 4)]


def base(d):
    if d not in BD:
        f = n64.ROOT / "runs/cs/base" / f"d_{F.HTAG}_{st0}_{d}.z"; g = D / f"d_{F.HTAG}_{st0}_{d}.z"
        if not f.exists(): f = g
        if not f.exists():
            w = S.Con(st0); q = w.base(HH, STAND + 1, st0); w.load(q); w.m.movie(HH[:STAND] + [0] * d + HH[STAND:] + [R] * 400)
            while w.m.polls < HEAD0 + d - 1: w.m.frame()
            g.write_bytes(zlib.compress(S.pickle.dumps(w.save()), 1))
        BD[d] = S.pickle.loads(zlib.decompress(f.read_bytes()))
    return BD[d]


def play(j, w):
    d = j["plan"]["plan"].get("d", 0); e = HH[:STAND] + [0] * d + HH[STAND:] + [int(v, 16) for v in j["tail"]]
    m.on_cpu([], None); c.load(base(d)); m.movie(e + [R] * 6000); m.dma_log(True); q = dict(on=None, w=None, done=None); first = [None]

    def hook(pc):
        if q["done"]: return
        for x in m.dma_log(True):
            if x[4] == 255 and not x[0] and q["on"] is None: q["on"] = x[7]; q["end"] = hex(x[1])
            if x[0] and q["on"] == x[7] and not 0x1C1000 <= x[1] < 0x201000 and not q["w"]: q["w"] = (hex(x[1]), x[3] + 8, x[4] + 1)
        if q["on"] is not None and (q["w"] or (pc & 0xFFFFFFFF) == sym("handle_sp_complete")):
            q["done"] = m.vi
            if w: bus(*w)
    while m.polls < len(e) - 14: m.frame()
    m.on_cpu(HOOKS, hook); v = m.vi
    while m.vi < v + 90 and not q["done"]: m.frame()
    m.on_cpu([], None)
    if not q["done"]: return dict(derail=None)
    sel, last, since, lv, tasks = None, m.u32(T), m.vi, [], {}; m.dma_log(True)
    while m.vi < q["done"] + 600 and m.vi - since < 60:
        m.frame(); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None)
        for x in m.dma_log(True):
            if x[4] and x[7] not in tasks and len(tasks) < 8: tasks[x[7]] = (m.vi - q["done"], hex(x[1]), x[4])
        if not lv or lv[-1][0] != m.s16(LV): lv.append((m.s16(LV), m.vi))
        if t != last: last, since = t, m.vi
        if sel and m.vi > sel + 200 or not w and m.vi > q["done"] + 200: break
    return dict(derail=q["done"], end=q.get("end"), own=q["w"], select=sel, alive=m.vi - since < 60, vi=m.vi, dbg=m.u8(0x8032D58C), aud=m.u8(AU), levels=lv, later=list(tasks.values()))


pool = [bytes.fromhex(x) for x in json.load(open(n64.ROOT / "runs/bs/pool.json"))]; pool = [d for d in pool if len(d) == 32]
fit = [d for d in pool if d[4] == 0 and d[12] == 0 and d[20]]; ok588 = [d for d in pool if d[4]]
at = [int(x, 16) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [0x32D588]
out, tally, n = open(D / f"force.{seed}.jsonl", "a"), collections.Counter(), 0
rng.shuffle(H); own = {}
while time.time() - t0 < secs:
    i, j = H[n % len(H)]; n += 1
    if i not in own:
        own[i] = r = play(j, None); print(i, "as it is", r, flush=True); out.write(json.dumps(dict(id=i, head=F.HTAG, set=st0, kind="as it is", **r)) + "\n")
    if not own[i]["derail"]: continue
    for kind, w in (("debug byte at 588", (0x32D588, rng.choice(ok588))), ("fit at 578", (0x32D578, rng.choice(fit)))):
        if kind[-3:] not in [hex(a)[-3:] for a in at]: continue
        r = play(j, w); tally[kind, own[i]["alive"], bool(r["select"]), r.get("alive")] += 1
        out.write(json.dumps(dict(id=i, head=F.HTAG, set=st0, kind=kind, d=w[1].hex(), natural=own[i]["alive"], **r)) + "\n"); out.flush()
        print(i, kind, r, flush=True)
    if n % 5 == 0: print("tally (kind, play lives by itself, select, alive)", dict(tally), flush=True)
print("RESULT", {str(k): v for k, v in tally.items()})
