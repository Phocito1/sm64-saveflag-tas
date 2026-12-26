"""S-10, RESEARCH ONLY (forced writes, L2). The real writes of the offline scan (address and first 32 bytes as the derailed task makes them), one by one, in run v3 just before the warp out of VCUtM fires.
    python scripts/bs_real.py <region,region,..> <k> <n> <seconds> <tag> [one]      one: one write per distinct address
Only single-row writes of up to 32 bytes from tasks with at most 64 written blocks. Resumable: runs/bs/real.<tag>.<k>.prog/.jsonl"""
import json, os, pickle, random, subprocess, sys, threading, time, collections
import numpy as np
from bs_lib import *
O = ROOT / "runs/bs"; n64.DLL = ROOT / "external/n64headless/libn64.dll"
R = dict(level_update=(0x2495C0, 0x24BFF0), area=(0x27A7B0, 0x27B6C0), level_script=(0x37E180, 0x380690), save_file=(0x279140, 0x27A7D0), data=(0x322F00, 0x335000), bss=(0x338000, 0x367000), engine=(0x385F00, 0x38F800), heap=(0xF4000, 0x1C0000), rodata=(0x335000, 0x338000))
regs, k, n, secs, tag = sys.argv[1].split(","), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
PR, LOG = O / f"real.{tag}.{k}.prog", O / f"real.{tag}.{k}.jsonl"
if "child" not in sys.argv:
    end = time.time() + secs
    if not PR.exists(): PR.write_text(json.dumps(dict(next=0, tally={})))
    while time.time() < end:
        a = list(sys.argv); a[4] = str(end - time.time())
        if subprocess.call([sys.executable, *a, "child"]) == 0: break
        p = json.loads(PR.read_text()); p["tally"]["emulator stuck"] = p["tally"].get("emulator stuck", 0) + 1; p["next"] += 1; PR.write_text(json.dumps(p))
    print("part", k, PR.read_text(), flush=True); sys.exit()
w = np.load(O / "writes.npy"); lo = w["dram"].astype(np.int64)
ok = (w["why"] != 6) & ((w["count"] & 255) == 0) & (w["len"] <= 32) & (w["blocks"] <= 64)
todo = []
for r in regs:
    a, b = R[r]; q = w[ok & (lo >= a) & (lo < b)]; seen = {}
    rows = [(r, int(x["dram"]), int(x["len"]), bytes(x["data"][:x["len"]]), int(x["n"]), int(x["pic"]), int(x["state"]), int(x["end"])) for x in q]
    random.Random(9).shuffle(rows)
    if "one" in sys.argv: rows = [x for x in rows if seen.setdefault(x[1], x) is x]
    todo += rows
todo = todo[k::n]
s, e = pickle.load(open(O / "v3_5040.pkl", "rb"))
m = N64(); m.load(s); m.movie(e)
while m.vi < 5160: m.frame()
st = m.save()
def run():
    lv, cr, sp, db, act = [], 0, 0, 0, 0
    while m.vi < 5202:
        m.frame(3); q = m.s16(LV); act = m.u32(G + 12)
        if q not in lv: lv.append(q)
        cr = m.u32(CR) or cr; sp = m.u16(0x8033B250) or sp; db = db or m.u8(0x8032D58C)
    return lv, cr, sp, db, act, m.u32(T)
beat = [time.time() + 20]
def dog():
    while True:
        time.sleep(1)
        if time.time() - beat[0] > 8: os._exit(3)
threading.Thread(target=dog, daemon=True).start()
m.load(st); ctl = run(); print("control", ctl, "writes", len(todo), flush=True)
for nm, a, d in (("zeros over 0x24AF20", 0x24AF20, bytes(32)), ("zeros over 0x24AF20, 8 bytes", 0x24AF20, bytes(8)), ("sDelayedWarpOp 0x17", 0x33B250, bytes.fromhex("0000001700010000"))):
    m.load(st); m.movie(e); force(m, a, d); print("positive control:", nm, run(), flush=True)
if "ctl" in sys.argv: sys.exit()
p = json.loads(PR.read_text()); tally, t0, out, i = collections.Counter(p["tally"]), time.time(), open(LOG, "a"), p["next"]
for i, (r, a, ln, d, cnt, pic, sid, end) in enumerate(todo[p["next"]:], p["next"]):
    if time.time() - t0 > secs: i -= 1; break
    PR.write_text(json.dumps(dict(next=i, tally=tally))); beat[0] = time.time()
    m.load(st); m.movie(e); force(m, a, d); x = run()
    if x[1] or x[2] or x[3]: kind = "SPECIAL"
    elif any(v not in (18, 16) for v in x[0]): kind = "OTHER LEVEL"
    elif x[:2] == ctl[:2] and abs(x[5] - ctl[5]) < 3: kind = "as control" if x[4] == ctl[4] else "other action"
    elif x[5] < ctl[5] - 1 or 16 not in x[0]: kind = "stops"
    else: kind = "other"
    tally[r + ": " + kind] += 1
    if kind not in ("as control", "stops"):
        out.write(json.dumps(dict(kind=kind, r=r, a=hex(a), len=ln, data=d.hex(), n=cnt, pic=pic, state=sid, end=hex(end), lv=x[0], cr=hex(x[1]), sp=hex(x[2]), dbg=x[3], act=hex(x[4]), t=x[5] - ctl[5])) + "\n"); out.flush()
PR.write_text(json.dumps(dict(next=i + 1, tally=tally)))
print("RESULT part", k, "of", n, "done", i + 1, "of", len(todo), dict(tally), flush=True)



