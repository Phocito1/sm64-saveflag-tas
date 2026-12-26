"""S-13, RESEARCH ONLY (forced writes, L2). Real junk blocks over every 8-aligned place that can matter when Mario leaves VCUtM in run v3. Unlike bs_sweep.py it looks at the level SCRIPT, not only at the level number,
because level 25's script can start (script_L2, register -1) while the level number stays 16 or 18.
    python scripts/de_sweep.py <regions, comma> <len 8|32> <rounds> <k> <n> <seconds> <tag>
resumable: runs/de/sweep.<tag>.<k>.prog and .jsonl (one line per trial that ends in the ending or the stage select, or on another new way)."""
import os, subprocess, sys, threading, time
from de_lib import *
REG = dict(ls=(0x37E1A0, 0x380690), lu=(0x2495E0, 0x24C000), ar=(0x27A7D0, 0x27B700), d1=(0x32D560, 0x32DE80), b1=(0x33B200, 0x33BB00), lsd=(0x38B8A0, 0x38BE40), rod=(0x336100, 0x336200))
ROMS = {"ending": (14, 0x4AC4B0), "castle": (14, 0x4545E0), "vcutm": (14, 0x461220), "bbh": (14, 0x3828C0), "intro": (20, 0x269EA0), "menu": (20, 0x2A6120), "main": (21, 0x2ABCA0), "entry": (16, 0x108A10)}
SIZE = {"ending": 0xC0, "castle": 0x820, "vcutm": 0x2B0, "bbh": 0x1090, "intro": 0x500, "menu": 0x490, "main": 0xA10, "entry": 0x40}
FIRST, LAST = 5150, 5190; FAULT = sym("__osFaultedThread")
def where(m):
    c = m.u32(CMD) & 0x7FFFFF
    for n, (s, r) in ROMS.items():
        b = m.u32(SEG + 4 * s) & 0x7FFFFF
        if b and b <= c < b + SIZE[n] and m.read(0x80000000 | b, 0x20) == ROM[r:r + 0x20]:
            if n == "intro": return "select" if c - b >= 0x190 and c - b < 0x22C else "splash" if c - b < 0x78 else "title"
            return n
    return "?" if c else "none"
def run(m):
    w = []; t0, since = m.u32(T), m.vi
    while m.vi < LAST:
        m.frame(2); x = where(m); t = m.u32(T)
        if t != t0: t0, since = t, m.vi
        if x != "main" and (not w or w[-1] != x): w.append(x)
        if m.u32(FAULT): w.append("crash"); break
        if x in ("ending", "select", "splash", "title") or (x == "castle" and m.vi > 5178): break
    return "-".join(w) + (" stops" if m.vi - since > 22 else "")
if __name__ == "__main__":
    regs, ln, rounds, k, n, secs, tag = sys.argv[1].split(","), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]), sys.argv[7]
    PR, LOG = O / f"sweep.{tag}.{k}.prog", O / f"sweep.{tag}.{k}.jsonl"
    if "child" not in sys.argv:
        end = time.time() + secs
        if not PR.exists(): PR.write_text(json.dumps(dict(next=0, tally={})))
        while time.time() < end:
            a = list(sys.argv); a[6] = str(end - time.time())
            if subprocess.call([sys.executable, *a, "child"]) == 0: break
            p = json.loads(PR.read_text()); p["tally"]["emulator stuck"] = p["tally"].get("emulator stuck", 0) + 1; p["next"] += 1; PR.write_text(json.dumps(p))
        print("part", k, PR.read_text(), flush=True); sys.exit()
    beat = [time.time() + 30]
    def dog():
        while True:
            time.sleep(1)
            if time.time() - beat[0] > 3: os._exit(3)
    m, s, e = plain(FIRST); e = e + [0] * 3000; threading.Thread(target=dog, daemon=True).start()
    ctl = run(m); seg15 = m.u32(SEG + 4 * 21) & 0x7FFFFF; seg0e = None
    m.load(s); seg0e = m.u32(SEG + 4 * 14) & 0x7FFFFF; seg15 = m.u32(SEG + 4 * 21) & 0x7FFFFF
    REG["s15"] = (seg15, seg15 + 0x660); REG["s0e"] = (seg0e, seg0e + 0x2B0)
    slots = [a for r in regs for a in range(REG[r][0] - (ln - 8 if ln <= 32 else 0) & ~7, REG[r][1], 8)]
    pool = [bytes.fromhex(x) for x in json.load(open(ROOT / "runs/bs" / ("pool8.json" if ln == 8 else "pool.json")))]
    rng = random.Random(1300 + ln); todo = [(a, rng.randrange(len(pool))) for _ in range(rounds) for a in slots][k::n]
    p = json.loads(PR.read_text()); tally, done = collections.Counter(p["tally"]), p["next"]; t0 = time.time(); out = open(LOG, "a"); i = done - 1
    print("control", ctl, "slots", len(slots), "todo", len(todo), "from", done, {r: tuple(hex(x) for x in REG[r]) for r in regs}, flush=True)
    for i, (a, j) in enumerate(todo[done:], done):
        if time.time() - t0 > secs: i -= 1; break
        PR.write_text(json.dumps(dict(next=i, tally=tally))); beat[0] = time.time()
        m.load(s); m.movie(e); force(m, a, pool[j][:ln]); r = run(m); tally[r] += 1
        if any(x in r for x in ("ending", "select", "bbh", "menu")): out.write(json.dumps(dict(r=r, a=hex(a), len=ln, data=pool[j][:ln].hex(), vi=m.vi)) + "\n"); out.flush()
    PR.write_text(json.dumps(dict(next=i + 1, tally=tally)))
    print("RESULT part", k, "done", i + 1, "of", len(todo), dict(tally), "seconds", round(time.time() - t0), flush=True)
