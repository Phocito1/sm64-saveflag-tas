"""Skeptic review of S-13, RESEARCH ONLY (forced write, L2). Own version of the mute-and-select test.
Plays an S-11 input list from POWER-ON in the chosen core, saves its own state just before the derail, then forces ONE real 32-byte block at the CPU call right after the first derailed task's own junk write
(or, when that task writes nothing, right after its long read is over and the SP has halted). The own write is taken back. Watched 300 VI after the menu opens, not 14.
    python verify/dz_mute.py <out.jsonl> <pic> <idx> <core xr|cm> <knobs 3:2> <seconds> <seed>"""
import collections, ctypes as C, json, pathlib, random, struct, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
import n64
import rsp_vk  # noqa: F401
out, pic, idx, core, knobs, secs, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], float(sys.argv[6]), int(sys.argv[7])
n64.DLL = ROOT / f"external/n64headless_{core}/libn64.dll"; m = n64.N64(recompiler=False)
for q in knobs.split(","): k, v = map(int, q.split(":")); m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
S = n64.sym; T, FILE, AU, DB, LV = S("gGlobalTimer"), S("gCurrSaveFileNum"), S("sAudioEnabled"), S("gDebugLevelSelect"), S("gCurrLevelNum")
assert (AU, S("gResetTimer"), DB) == (0x8032D57C, 0x8032D584, 0x8032D58C), "addresses"
H, seen = [], set()
for g in sorted((ROOT / "runs/ss").glob("hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j.get("mode") == "ii8" and j["pic"] == pic and "tail" in j and "cpu" in j and tuple(j["tail"]) not in seen: seen.add(tuple(j["tail"])); H.append(j)
j = H[idx]; PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53
e = [int(v, 16) for v in (PB["input"] + ["00000000"] * 60)[:HN]] + [int(v, 16) for v in j["tail"]] + [0x00100000] * 4000
m.movie(e)
while m.vi < 4900: m.frame()
st0 = m.save(); m.dma_log(True); first, cuts = None, []
while m.vi < 5200 and not first:
    m.frame()
    for x in m.dma_log(True):
        if x[4] and not x[0]: first = first or (m.vi, hex(x[1]), m.u32(S("gAudioTaskIndex")) & 1)
print("start", pic, idx, core, knobs, "derail", first, "S-11 says", j["first"], j["end"], flush=True)
F = open(out, "a"); head = dict(pic=pic, idx=idx, core=core, knobs=knobs, derail=first)
if not first: F.write(json.dumps(dict(head, kind="no derail")) + "\n"); sys.exit()
m.load(st0); m.movie(e)
while m.vi < first[0] - 2: m.frame()
st = m.save(); base = m.rdram(0x32D560, 0x60); HOOKS = [S(s) for s in ("osRecvMesg", "osSendMesg", "__osDisableInt", "handle_sp_complete", "sequence_channel_process_script", "cur_obj_update", "handle_vblank")]
bus = lambda a, d: [m.w32(0xA0000000 | a + i, int.from_bytes(d[i:i + 4], "big")) for i in range(0, len(d), 4)]


def play(w, until=None):
    """w None = as it is, else (address, bytes)"""
    m.on_cpu([], None); m.load(st)
    if core == "xr": m.d.n64_rob_reset()
    m.movie(e); m.dma_log(True); q = dict(on=None, w=None, done=None, calls=0)
    def hook(pc):
        if q["done"]: return
        q["calls"] += 1
        for x in m.dma_log(True):
            if x[4] and not x[0] and q["on"] is None: q["on"] = x[7]
            if x[0] and q["on"] == x[7] and not 0x1C1000 <= x[1] < 0x201000 and not q["w"]: q["w"] = (x[1], x[3] + 8, x[4] + 1)
        halted = q["on"] is not None and (pc & 0xFFFFFFFF) == S("handle_sp_complete")
        if q["w"] or halted:
            q["done"] = (m.vi, "after own write" if q["w"] else "at task end")
            if w:
                if q["w"] and 0x32D560 <= q["w"][0] < 0x32D5C0: a = q["w"][0]; bus(a, base[a - 0x32D560:a - 0x32D560 + 32] if a + 32 <= 0x32D5C0 else b"")
                bus(*w)
    m.on_cpu(HOOKS, hook)
    while m.vi < first[0] + 6 and not q["done"]: m.frame()
    m.on_cpu([], None); sel = None; last, since = m.u32(T), m.vi; aud = []
    while m.vi < 5600 and m.vi - since < 60:
        m.frame(); t = m.u32(T); sel = sel or (m.vi if m.s16(FILE) == 4 else None); v = m.u8(AU)
        if not aud or aud[-1][1] != v: aud.append((m.vi, v))
        if t != last: last, since = t, m.vi
        if until and m.vi >= until: break
        if sel and m.vi > sel + 300: break
    return dict(moment=q["done"], own=q["w"] and (hex(q["w"][0]), *q["w"][1:]), select=sel, alive=m.vi - since < 60, vi=m.vi, aud=aud[:5])


pool = [bytes.fromhex(x) for x in json.load(open(ROOT / "runs/bs/pool.json"))]
fit = [d for d in pool if len(d) == 32 and d[4] == 0 and d[12] == 0 and d[20]]
ref = json.load(open(ROOT / "runs/de/mute.32.json")); mine = {d.hex() for d in fit}; theirs = {d for a, d in ref if a == 0x32D578}
print("pool", len(pool), "distinct", len(set(pool)), "fit at 578 by my rule", len(fit), "theirs", len(theirs), "common", len(mine & theirs), flush=True)
fit = [bytes.fromhex(d) for d in sorted(theirs | mine)]; rng = random.Random(f"dz{seed}"); tally = collections.Counter(); t0 = time.time(); n = 0; chain = 0; ref14 = [int(v, 16) for v in json.load(open(ROOT / "runs/library/stagesel_direct_1.json"))["input"]]; press = [v & ~0x00100000 for v in ref14[2388:max(i for i, v in enumerate(ref14) if v & ~0x00100000) + 1]]
KIND = ["fits", "fits", "fits", "debug only at 588", "fits but audio byte 1", "random block at 578"]
while time.time() - t0 < secs:
    kind = "as it is" if n == 0 else "own write taken back" if n == 1 else KIND[n % 6]; n += 1
    if kind == "as it is": w = None
    elif kind == "own write taken back": w = (0x38F800, bytes(32))
    elif kind == "fits": w = (0x32D578, rng.choice(fit))
    elif kind == "debug only at 588": w = (0x32D588, rng.choice(pool))
    elif kind == "random block at 578": w = (0x32D578, rng.choice(pool))
    else: d = bytearray(rng.choice(fit)); d[4] = 1; w = (0x32D578, bytes(d))
    r = play(w); tally[kind, ("select" if r["select"] else "no select") + (" alive" if r["alive"] else " stops")] += 1
    if kind.startswith("fits") and r["select"] and r["alive"] and chain < 2:      # rest of the way by input: the presses of stagesel_direct_1, then watch level 25
        chain += 1; play(w, r["select"]); p0 = m.polls; s1 = m.save(); r["chain"] = None
        for wait in range(4):
            m.load(s1); m.d.n64_rob_reset() if core == "xr" else None
            x = (e + [0x00100000] * 9000)[:p0 + wait] + press + [0] * 6000; m.movie(x); v0 = m.vi; l25 = None
            while m.vi < v0 + 500 and not l25: m.frame(); l25 = m.vi if m.s16(LV) == 25 else None
            if l25:
                pv = None
                while m.polls < p0 + wait + len(press): m.frame()
                m.frame(600); t1 = m.u32(T); wd, ht, b = m.image(); rgb = bytearray(wd * ht * 3); rgb[0::3], rgb[1::3], rgb[2::3] = b[2::4], b[1::4], b[0::4]
                rsp_vk.png(str(ROOT / f"runs/dz_review/pic/chain_{core}_{pic}_{idx}_{chain}.png"), wd, ht, bytes(rgb)); m.frame(30)
                r["chain"] = dict(wait=wait, level25_vi=l25, level_later=m.s16(LV), timer_runs=m.u32(T) != t1, vi=m.vi, audio_on=m.u8(AU)); break
        print("CHAIN", r["chain"], flush=True)
    F.write(json.dumps(dict(head, kind=kind, d=w and w[1].hex(), **r)) + "\n"); F.flush()
    if n < 9: print(kind, r, flush=True)
print("RESULT", pic, idx, core, knobs, {" / ".join(k): v for k, v in sorted(tally.items())}, flush=True)
