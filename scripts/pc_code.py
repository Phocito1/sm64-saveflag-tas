"""S-20, RESEARCH ONLY (state + forced bytes, L2): the CPU runs the sound chip's program. Program copies over CPU code (level update functions first). Fast screening in the recompiler core of S-13 (state of v3 at VI 5040, not cm); hits must be repeated in cm.
    python scripts/pc_code.py <seconds> <part> <parts> <list name> [VI of the write, comma separated]     list = runs/pc/list.<name>.json of [target, source, length halfword]  -> runs/pc/code.<list>.<part>.jsonl"""
import os, threading
from de_lib import *
import pc_lib as Q
secs, part, parts, name = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; W = [int(v) for v in sys.argv[5].split(",")] if len(sys.argv) > 5 else [5060]
O = ROOT / "runs/pc"; m, s0, e = plain(min(W)); e += [0] * 3000; beat = [time.time()]; S = {W[0]: s0} if W[0] == min(W) else {}
for v in W:
    m.load(s0); m.movie(e)
    while m.vi < v: m.frame()
    S[v] = m.save()
REG = 0x8038BE24; rom = ROM[0xE7740 - 0x80:0xE7740 - 0x80 + 0x1000]; im = bytearray(rom); im[0xEA0:] = m.rdram(0x32D560, 0x160); IM = bytes(im) * 2
OUT = O / f"code.{name}.{part}.jsonl"; had = {(tuple(j["w"]), j["at"]) for j in map(json.loads, open(OUT))} if OUT.exists() else set(); F = open(OUT, "a"); cur = [None]; LIM = int(os.environ.get("PC_LIM", 90))


def dog():
    while True:
        time.sleep(1)
        if time.time() - beat[0] > 12: F.write(json.dumps(dict(w=cur[0][0], at=cur[0][1], out="emulator stuck", ok=False)) + "\n"); F.flush(); os._exit(3)


threading.Thread(target=dog, daemon=True).start(); c, t0, n = collections.Counter(), time.time(), 0
def bytes_of(src, L):
    r, k = Q.shape(L); a = src & 0xFF8; N = r * k; x = IM[a:a + 0x1000]; return (x * (N // 4096 + 1))[:N]
for w in json.load(open(O / f"list.{name}.json"))[part::parts]:
    for at in W:
        if (tuple(w), at) in had: continue
        if time.time() - t0 > secs: break
        beat[0] = time.time(); cur[0] = (w, at); m.load(S[at]); m.movie(e); d = bytes.fromhex(w[1]) if isinstance(w[1], str) else bytes_of(w[1], w[2])
        for i in range(0, len(d), 4): m.w32(0xA0000000 | w[0] + i, int.from_bytes(d[i:i + 4], "big"))
        regs, lv, end, sel, tl, since = [], [], None, None, m.u32(T), m.vi
        while m.vi < at + 360:
            m.frame(2); beat[0] = time.time(); q = m.s16(LV); g = m.u32(REG); t = m.u32(T)
            if t != tl: tl, since = t, m.vi
            if not lv or lv[-1] != q: lv.append(q)
            if g and (not regs or regs[-1] != g) and len(regs) < 6: regs.append(g)
            if ending(m): end = end or m.vi
            if m.s16(FILE) == 4: sel = sel or m.vi
            if m.vi - since > LIM or end and m.vi > end + 200: break
        al = m.vi - since <= LIM; o = ("ENDING" if end else "SELECT" if sel else "L" + "-".join(map(str, lv))) + ("" if al else " stops"); c[o] += 1; n += 1
        F.write(json.dumps(dict(w=w, at=at, lim=LIM, out=o, ok=al, regs=[hex(g) for g in regs], end=end, vi=m.vi)) + "\n")
        if end or sel or n % 200 == 0: F.flush(); print(round(time.time() - t0), n, [x if isinstance(x, str) else hex(x) for x in w], at, o, regs, dict(c), flush=True)
F.flush(); print("RESULT", n, round(time.time() - t0), dict(c), flush=True)
