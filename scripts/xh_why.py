"""S-08: outcome of the first derail against the notes with a bad pan. SEARCH ONLY (L2). python scripts/xh_why.py <seconds> <seed>   -> runs/xh/why.<head>.<seed>.jsonl"""
import collections, json, random, struct, sys, time
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, sym, R
MID = 2271


def notes(ram):
    base, o = struct.unpack_from(">I", ram, sym("gNotes") & 0xFFFFFF)[0] & 0xFFFFFF, []
    for i in range(16):
        a = base + 0xC0 * i
        if ram[a] >> 7:
            o.append([i, ram[a:a + 0xC0].hex()])
    return o


def bad(ram, ost):
    """The first commands with an impossible size in the audio list: [index, opcode, words, words before]"""
    a, z = struct.unpack(">2I", ost[48:56])
    a &= 0xFFFFFF
    c = struct.unpack_from(f">{z // 4}I", ram, a)
    o = []
    for i in range(0, len(c), 2):
        op, n = c[i] >> 24, c[i + 1] & 0xFFFF
        if op == 8 and not c[i] >> 16 & 0xFF and n > 0x1000 or op == 2 and n > 0x1000:
            o.append([i // 2, len(c) // 2, [f"{v:08x}" for v in c[max(i - 6, 0):i + 6]]])
    return hex(a), o[:3]


def run(w):
    """Goes on from poll FAR (state in the plain core) to the derail. -> (kind, address, vi, snapshot)"""
    p = w.plain
    p.dma_log(True)
    for _ in range(14):
        pre = (p.rdram(), p.rsp_mem(), p.read(p.u32(sym("gAudioTask")), 0x50)) if p.vi in (4992, 4993) else None
        v = p.vi
        p.frame()
        for x in p.dma_log(True):
            if x[4]:
                std = x[4] == 255 and x[2] == 0x380 and not x[0]
                return "std" if std else "odd", x[1], p.vi, pre, [x[2], x[3], x[4], x[5], x[6]]
        if v == 4993:
            keep = pre
    return "none", 0, p.vi, keep, None


if __name__ == "__main__":
    secs, seed = float(sys.argv[1]), int(sys.argv[2])
    rng, w, E, P = random.Random(seed), H.World(), L.Eval(), H.plans()
    E.ev.add(*L.P_first())
    f, n, t0, lap = open(D / f"why.{H.TAG}.{seed}.jsonl", "a"), collections.Counter(), time.time(), collections.Counter()
    while time.time() - t0 < secs:
        pl, r0 = rng.choice(P), rng.randint(HEAD + 12, MID - 1)
        press = {**H.presses(rng, HEAD + 2, r0 - 1, rng.randint(0, 6)), **H.presses(rng, r0, MID - 1, rng.randint(0, 3))}
        t = time.time()
        w.head()
        w.walk(pl, r0, press, HEAD + 1, MID - 1)
        mid = w.g.t.save()
        lap["trunk"] += time.time() - t
        for j in range(16):
            pl2 = dict(pl)
            free = [q for q in range(2273, 2300, 2)]
            new = set(q for q in pl["dec"] if q in free)
            k = len(new)
            for _ in range(rng.choice((0, 1, 2, 4, 9))):
                if new:
                    new.discard(rng.choice(sorted(new)))
            while len(new) < k:
                new.add(rng.choice(free))
            pl2["dec"] = sorted(new) + [2301, 2302]
            t = time.time()
            w.g.t.load(mid)
            late = H.presses(rng, MID, FAR, rng.randint(0, 4))
            after = [H.CC[rng.randrange(4)] if rng.random() < .2 else 0 for _ in range(3)]
            t2 = w.tail(pl2, r0, late, MID, after)
            lap["tail"] += time.time() - t
            n["tries"] += 1
            if not t2:
                n["missed"] += 1
                continue
            t = time.time()
            w.plain.movie(w.inputs(t2) + [R] * 200)
            kind, a, vi, pre, x = run(w)
            lap["end"] += time.time() - t
            n[kind] += 1
            st = None
            if kind == "std" and pre:
                i, st = E.add(pre)
                if i >= 0:
                    H.keep(E, i, st)
                    E.d.fe_drop(i)
            f.write(json.dumps(dict(v=n["trunk"], kind=kind, a=a, vi=vi, x=x, st=st, dec=pl2["dec"], signs=pl["signs"], r0=r0, press=press, late=late, after=after, bad=bad(pre[0], pre[2]) if pre else None, notes=[(i, h[:0x90]) for i, h in notes(pre[0]) if h[24:28] > "0200" or h[28:32] > "0200"] if pre else None)) + "\n")
        n["trunk"] += 1
        f.flush()
    print("RESULT", H.TAG, seed, dict(n), {k: round(v, 1) for k, v in lap.items()}, flush=True)
    
    