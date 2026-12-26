"""N-06 step 5: many pictures x many sounds. SEARCH ONLY: tries start from save states of an input-only run (L2); a hit counts only after a replay from power-on.
    python scripts/pair_farm.py <out prefix> <seconds> <seed> [seed ..]       one emulator per seed (at most 6), resumable: files are appended, use new seeds
Round: random movement plan, camera (poll from which R is held, random C-left/right clicks before it) -> real derail -> picture. Offline: this picture at every list end with
the RSP states of runs/pair/states.json. If a pair writes to the save flags, late C-down patterns are played on this input to reach that sound. The save block in RAM is
compared before and after EVERY derail, whatever the reason."""
import collections
import hashlib
import json
import random
import subprocess
import sys
import time
ELO, EHI = 0x1D1F00, 0x1D2280


def worker(prefix, seconds, seed):
    import pair_lib as P
    P.DLL = "external/pair/pair_eval2.dll"
    from pair_gen import Gen, F, R
    from pair_late import patterns, press
    from n64 import CL, CR
    ev = P.Eval()
    ids = [P.Rec(ev, P.ROOT / q["path"]).id for q in json.load(open(P.ROOT / "runs/pair/states.json"))]
    ev.d.pe_limit(30000)
    g, rng, f, t0 = Gen(), random.Random(seed), open(f"{prefix}.{seed}.jsonl", "a"), time.time()
    m, n, seen, out, lap = g.t.m, collections.Counter(), set(), set(), collections.Counter()
    HEAD, shown = F.BASE + F.SHIFT, 0

    def note(**k):
        f.write(json.dumps(k) + "\n")
        f.flush()

    def play(state, tail, watch=6):
        """-> (list end, picture, writes of all odd tasks [(address, bytes, rows - 1, task)], save block changed) or None"""
        if state:
            m.load(state)
        e = g.e[:HEAD] + [int(v, 16) for v in tail]
        m.movie(e + [R] * 400)
        m.dma_log(True)
        save, first, fb, bad, wr, left = m.rdram(0x207700, 0x30), None, b"", {}, [], watch
        for _ in range(400):
            if first is None and m.polls > len(e) - 12:
                fb = m.rdram(P.FB1, P.FBN)
            m.frame()
            log = m.dma_log(True)
            for x in log:
                if x[4] and x[7] not in bad:
                    bad[x[7]] = len(bad)
                    if first is None:
                        first = x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0
                if x[0] and x[7] in bad and len(wr) < 200:
                    wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
            if first is not None:
                left -= 1
                if left < 0:
                    now = m.rdram(0x207700, 0x30)
                    return first, fb, wr, now != save, now
            elif m.polls > len(e) + 6:
                return None
        return None

    def real(a, tail, tag):
        n["derails"] += 1
        w = [x for x in a[2] if not 0x1C1000 <= x[0] < 0x201000]
        out.add((a[0], tuple(w[:6])))
        near = [x for x in w if x[2] == 0 and 0x2076D8 <= x[0] < 0x207730]
        if a[3] or near:
            n["REAL HITS"] += 1
            note(HIT=[[hex(x[0]), *x[1:]] for x in near], changed=a[3], save=a[4].hex(), tag=tag, end=hex(a[0]), tail=tail)
            print("REAL HIT", tag, near, "changed", a[3], flush=True)
            return True

    clock = [time.time()]

    def tick(k):
        lap[k] += time.time() - clock[0]
        clock[0] = time.time()
    while time.time() - t0 < seconds:
        c, kinds = [], {}
        for pl in F.plans(rng, rng.choice((2228, 2230, 2232, 2234, 2236))):
            kinds.setdefault((pl["yaw1"], pl["n2"], round(pl["xs"][1], -4)), pl)      # one plan per view direction
        c = list(kinds.values())
        rng.shuffle(c)
        tick("plan")
        if not c:
            continue
        jobs = []
        for _ in range(8):                                                 # 8 cameras for one speed plan
            r0, cam = rng.randint(2193, 2225), {}
            if rng.random() < .7:
                q = rng.randint(2192, 2200)
                while q < r0:
                    cam[q] = rng.choice((CL, CR))
                    q += rng.randint(2, 9)
            jobs.append((r0, cam))
        for (r0, cam), i in [(j, i) for j in jobs for i in range(min(len(c), 5))]:
            pl, kick = c[i], 0 if c[i]["xs"][1] <= -79900 else 1
            n["plans"] += 1
            if time.time() - t0 > seconds:
                break
            try:
                if i == 0:
                    pre = None
                    g.prefix(pl, r0, cam)
                    pre = g.t.save()
                    tick("prefix")
                elif pre is None:
                    continue
                else:
                    g.t.load(pre)
                tail = g.branch(pl, kick)
            except RuntimeError:
                tail = None
            tick("branch")
            if tail is None:
                n["missed"] += 1
                continue
            a = play(None, tail)
            tick("base")
            if a is None:
                n["no derail"] += 1
                continue
            real(a, tail, "base")
            h = hashlib.md5(a[1][640 * 158:640 * 196]).hexdigest()[:8]
            if h in seen or h == "14e764bc":
                n["old or black picture"] += 1
                continue
            seen.add(h)
            n["pictures"] += 1
            hits, t = ev.ends(ids, [a[1]], ELO, EHI, threads=3, most=2000)
            n["evals"] += t[0]
            n["bank20"] += t[2]
            tick("offline")
            place = collections.defaultdict(set)
            for s, p, e, ad, l, why, k in hits:
                place[e, ad, l, k].add(ids.index(s))
            note(pic=h, end=hex(a[0]), wr=[[hex(x[0]), *x[1:]] for x in a[2][:4]], r0=r0, kick=kick, tail="".join(tail))
            if not place:
                continue
            n["places"] += len(place)
            note(PLACE=[[hex(e), hex(ad), l, k, sorted(v)] for (e, ad, l, k), v in place.items()], pic=h, r0=r0, kick=kick, cam={str(k): v for k, v in cam.items()},
                 plan={k: (sorted(v) if isinstance(v, (set, tuple)) else v) for k, v in pl.items()}, tail=tail, tried=False)
            print("PLACE", h, [(hex(e), hex(ad), l, k, len(v)) for (e, ad, l, k), v in place.items()], flush=True)
            m.load(g.s[0])
            L = len(tail)
            m.movie(g.e[:HEAD] + [int(v, 16) for v in tail] + [R] * 400)
            while m.polls < HEAD + L - 17:
                m.frame()
            st, ends, want = m.save(), collections.Counter(), {e for e, *_ in place}
            for s in patterns(L - 16, L - 7):
                n["steer"] += 1
                t2 = press(tail, s)
                b = play(st, t2, 4)
                if b:
                    ends[b[0]] += 1
                    n["steer end right"] += b[0] in want
                    real(b, t2, f"steer {h} {s}")
            note(steered=h, want=[hex(e) for e in want], ends={hex(k): v for k, v in sorted(ends.items())})
            print("  steered", h, "want", [hex(e) for e in want], "ends", {hex(k): v for k, v in sorted(ends.items())}, flush=True)
            tick("steer")
        if n["plans"] >= shown:
            shown = n["plans"] + 200
            print(round(time.time() - t0), dict(n), "distinct outcomes", len(out), {k: round(v) for k, v in lap.items()}, flush=True)
    note(total=dict(n), distinct=len(out), seconds=seconds, seed=seed, states=len(ids))
    print("RESULT", seed, dict(n), "distinct outcomes", len(out), {k: round(v) for k, v in lap.items()}, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], sys.argv[2], s], stdout=open(f"{sys.argv[1]}.{s}.log", "a"), stderr=subprocess.STDOUT) for s in sys.argv[3:9]]
        for p in ps:
            p.wait()
