"""N-06 step 5b: many more sounds for the pictures that pair_farm.py marked as able to write to the save flags. SEARCH ONLY (save states, L2).
    python scripts/pair_steer.py <out prefix> <seconds> <seed[,seed ..]> [picture[,picture ..]]
Separable axis: moving a speed decay (stick back on one landing frame) between the early jumps and the end of the jump chain keeps the speed and usually the
picture, but changes the sound; then 143 late C-down patterns on each. Every derail is checked for a write into 0x207700 to 0x20772F.
A hit is run on for 120 video frames: 'timer' tells how far the game got (from a state, so only a hint)."""
import collections
import glob
import hashlib
import json
import random
import subprocess
import sys
import time


def worker(prefix, seconds, seed):
    import pair_lib as P
    from pair_gen import Gen, F, R
    from pair_late import patterns, press
    from n64 import sym
    places = {}
    for g in sorted(glob.glob(str(P.ROOT / "runs/pair/farm.*.jsonl"))):
        for l in open(g):
            if '"PLACE"' in l and l.endswith("\n"):
                q = json.loads(l)
                places.setdefault((q["pic"], json.dumps(q["plan"]), q["r0"]), q)
    places = sorted(places.values(), key=lambda q: (q["pic"], q["r0"]))
    if len(sys.argv) > 5:                                                     # only these pictures
        places = [q for q in places if q["pic"] in sys.argv[5].split(",")]
    g, rng, f, t0, n, HEAD = Gen(), random.Random(seed), open(f"{prefix}.{seed}.jsonl", "a"), time.time(), collections.Counter(), F.BASE + F.SHIFT
    m, T, sounds, turn = g.t.m, sym("gGlobalTimer"), set(), seed
    print("places", len(places), [q["pic"] for q in places], flush=True)

    def run(state, tail):
        m.load(state)
        e = g.e[:HEAD] + [int(v, 16) for v in tail]
        m.movie(e + [R] * 400)
        m.dma_log(True)
        save, first, fb, bad, wr, left = m.rdram(0x207700, 0x30), None, b"", {}, [], 6
        for _ in range(400):
            if first is None and m.polls > len(e) - 12:
                fb = m.rdram(P.FB1, P.FBN)
            m.frame()
            for x in m.dma_log(True):
                if x[4] and x[7] not in bad:
                    bad[x[7]] = len(bad)
                    if first is None:
                        first = x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0
                if x[0] and x[7] in bad and len(wr) < 60:
                    wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
            if first is not None:
                left -= 1
                if left < 0:
                    now, a = m.rdram(0x207700, 0x30), None
                    if now != save:
                        a = m.u32(T)
                        for _ in range(120):
                            m.frame()
                        a = m.u32(T) - a
                    return first, hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8], wr, now, now != save, a
            elif m.polls > len(e) + 6:
                return None

    while time.time() - t0 < seconds:
        q = places[turn % len(places)]
        turn += 1
        pl = dict(q["plan"], signs={int(k): v for k, v in q["plan"]["signs"].items()})
        total, js = len(pl["early"]) + pl["late"], F.jumps(pl["p"])
        free = [x + 1 for x in js[:-1] if x + 1 != 2222]
        k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
        kick = rng.choice((q["kick"], q["kick"], 0, 1, 2))
        n["variants"] += 1
        try:
            tail = g.play(pl, q["r0"], kick, {int(k): v for k, v in q["cam"].items()})
        except RuntimeError:
            tail = None
        a = tail and run(g.s[0], tail)
        if not a:
            n["variant missed or no derail"] += 1
            continue
        if a[1] != q["pic"]:
            n["other picture"] += 1
            continue
        n["same picture"] += 1
        L, want, ends = len(tail), {int(x[0], 16) for x in q["PLACE"]}, collections.Counter()
        m.load(g.s[0])
        m.movie(g.e[:HEAD] + [int(v, 16) for v in tail] + [R] * 400)
        while m.polls < HEAD + L - 18:
            m.frame()
        st = m.save()
        for s in [()] + patterns(L - 17, L - 8):
            t2 = press(tail, s)
            n["runs"] += 1
            b = run(st, t2)
            if not b:
                continue
            n["derails"] += 1
            ends[b[0]] += 1
            sounds.add((b[0], str(b[2][:4])))
            n["right end"] += b[0] in want
            if b[4]:
                aimed = [x for x in b[2] if x[2] == 0 and 0x2076D8 <= x[0] < 0x207730]
                fl = int.from_bytes(b[3][8:12], "big")
                n["save block hits"] += 1
                n["aimed hits"] += bool(aimed)
                n["key bit"] += bool(fl & 0xF0 and aimed)
                n["game goes on (state)"] += b[5] > 20 and bool(aimed)
                f.write(json.dumps(dict(HIT=aimed, pic=q["pic"], end=hex(b[0]), flags=f"{fl:08x}", save=b[3].hex(), wr=b[2][:8], timer=b[5], late=s, early=pl["early"], lateholds=pl["late"], kick=kick, tail=t2)) + "\n")
                f.flush()
                if aimed:
                    print("HIT", q["pic"], hex(b[0]), f"{fl:08x}", b[2][:3], "timer +", b[5], s, flush=True)
        print(round(time.time() - t0), dict(n), "outcomes", len(sounds), q["pic"], "want", [hex(x) for x in want], "near", sorted(hex(x) for x in ends if any(abs(x - w) < 0x20 for w in want)), flush=True)
    f.write(json.dumps(dict(total=dict(n), outcomes=len(sounds), seed=seed, seconds=seconds)) + "\n")
    print("RESULT", seed, dict(n), "outcomes", len(sounds), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], sys.argv[2], s, *sys.argv[4:5]], stdout=open(f"{sys.argv[1]}.{s}.log", "a"), stderr=subprocess.STDOUT) for s in sys.argv[3].split(",")]
        for p in ps:
            p.wait()
