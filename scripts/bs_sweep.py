"""S-10, RESEARCH ONLY (forced writes, L2). Junk or zeros over every 8-aligned place that matters while Mario leaves VCUtM in run v3. Watches level, action, credits pointer and special warp.
    python scripts/bs_sweep.py exec                                         executed words, video frames 5126 to 5200 -> runs/bs/exec.json
    python scripts/bs_sweep.py <code|lo-hi:step> <zero|pool file> <k> <n> <seconds> <tag> [len 32] [first vi 5126] [last vi 5204]
resumable: runs/bs/sweep.<tag>.<k>.jsonl, one line per trial that differs from the control, plus counts."""
import json, os, pickle, subprocess, sys, threading, time, collections
from bs_lib import *
O = ROOT / "runs/bs"
n64.DLL = ROOT / "external/n64headless/libn64.dll"

def boot(first):
    s, e = pickle.load(open(O / "v3_5040.pkl", "rb"))
    m = N64(); m.load(s); m.movie(e)
    while m.vi < first: m.frame()
    return m, m.save(), e

def run(m, last):
    seen, cr, sp, dbg = [], 0, 0, 0
    while m.vi < last:
        m.frame(3)
        q = (m.s16(LV), m.s16(AR))
        if not seen or seen[-1] != q: seen.append(q)
        c = m.u32(CR)
        if c: cr = c
        d = m.u16(0x8033B250)
        if d: sp = d
        if m.u8(0x8032D58C): dbg = 1
    return seen, cr, sp, dbg, m.u32(G + 12), m.u32(T)

if sys.argv[1] == "exec":
    m, s, e = boot(5126)
    hit = set()
    m.recompiler(False, True)
    R = ((0x80246000, 0x80322F00), (0x80378800, 0x80385F00))
    m.on_cpu([a for lo, hi in R for a in range(lo, hi, 4)], lambda pc: hit.add(pc | 0x80000000))
    while m.vi < 5204: m.frame()
    json.dump(sorted(hit), open(O / "exec.json", "w")); print("executed words", len(hit), obs(m)); sys.exit()

where, what, k, n, secs, tag = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
ln = int(sys.argv[7], 0) if len(sys.argv) > 7 else 32
first, last = (int(sys.argv[8]), int(sys.argv[9])) if len(sys.argv) > 9 else (5126, 5204)
PR, LOG = O / f"sweep.{tag}.{k}.prog", O / f"sweep.{tag}.{k}.jsonl"
if "child" not in sys.argv:
    end = time.time() + secs
    if not PR.exists(): PR.write_text(json.dumps(dict(next=0, tally={})))
    while time.time() < end:
        rc = subprocess.call([sys.executable, *sys.argv, "child"] if len(sys.argv) > 9 else [sys.executable, *sys.argv, *([str(ln)] if len(sys.argv) < 8 else []), str(first), str(last), "child"])
        if rc == 0: break
        p = json.loads(PR.read_text()); p["tally"]["emulator stuck"] = p["tally"].get("emulator stuck", 0) + 1; p["next"] += 1; PR.write_text(json.dumps(p))
    print("part", k, PR.read_text(), flush=True); sys.exit()
if where == "code":
    ex = json.load(open(O / "exec.json"))
    todo = sorted({(h & ~7) - d for h in ex for d in range(0, ln, 8)})
    import random
    random.Random(5).shuffle(todo)
    PRI = ((0x802495E0, 0x8024C000), (0x8027A7D0, 0x8027B700), (0x8037E1A0, 0x80380690))        # level_update.o, area.o, level_script.o first
    todo.sort(key=lambda a: not any(lo - ln < a < hi for lo, hi in PRI))
else:
    r, st = where.split(":"); lo, hi = (int(x, 16) for x in r.split("-")); todo = list(range(lo, hi, int(st, 0)))
todo = todo[k::n]
pool = [bytes(ln)] if what == "zero" else [bytes.fromhex(x)[:ln] for x in json.load(open(O / what))]
p = json.loads(PR.read_text()); tally, done = collections.Counter(p["tally"]), p["next"]
beat = [time.time() + 20]
def dog():
    while True:
        time.sleep(1)
        if time.time() - beat[0] > 10: os._exit(3)
m, s, e = boot(first)
threading.Thread(target=dog, daemon=True).start()
m.load(s); ctl = run(m, last)
t0, out = time.time(), open(LOG, "a")
for i, a in enumerate(todo[done:], done):
    if time.time() - t0 > secs: break
    PR.write_text(json.dumps(dict(next=i, tally=tally))); beat[0] = time.time()
    d = pool[(i * 7919 + k) % len(pool)]
    m.load(s); force(m, a, d)
    r = run(m, last)
    if r[0] == ctl[0] and r[1:4] == ctl[1:4] and r[5] == ctl[5]: kind = "same" if r[4] == ctl[4] else "same way, other action"
    elif r[1] or (r[2] and r[5] > ctl[5] - 60) or r[3]: kind = "SPECIAL"
    elif len(r[0]) > 1 and any(x[0] not in (18, 16) for x in r[0]): kind = "OTHER LEVEL"
    elif r[5] < ctl[5] - 3: kind = "stops"
    else: kind = "other"
    tally[kind] += 1
    if kind not in ("same", "stops"):
        out.write(json.dumps(dict(kind=kind, a=hex(a), len=ln, data=d.hex() if what != "zero" else "0", seen=r[0], cr=hex(r[1]), sp=hex(r[2]), dbg=r[3], act=hex(r[4]), t=r[5] - ctl[5])) + "\n"); out.flush()
else:
    PR.write_text(json.dumps(dict(next=len(todo), tally=tally)))
print("RESULT part", k, "of", n, "done", min(i + 1, len(todo)), "of", len(todo), dict(tally), "control", ctl, flush=True)

