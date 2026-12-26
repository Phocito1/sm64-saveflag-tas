"""S-05: how often do derails happen, and how often does the game survive, with a given head?
    python scripts/su_rate.py make <new|old> <count> <seed> <dir>     random plans of runs/fast/plans.*.jsonl -> <dir>/<name>.json, full input lists. TOOLING: the stick is aimed from a save state of an input-only run.
    python scripts/su_rate.py run <dir> <workers> [watch 5000]        plays them from POWER-ON, fresh process each, real pictures, input only, no state, no RAM write -> <dir>/<name>.txt, resumable
    python scripts/su_rate.py show <dir>"""
import collections
import glob
import json
import pathlib
import random
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
R = 0x00100000


def make(which, count, seed, out):
    if which == "new":
        import su_patch  # noqa: F401
    from pair_gen import Gen, F
    from n64 import CL, CR
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lines = [l for p in sorted(glob.glob(str(ROOT / "runs/fast/plans.*.jsonl"))) for l in open(p) if l.endswith("\n")]
    rng, g, k, tried = random.Random(seed), Gen(), 0, 0
    while k < count and tried < 6 * count:
        tried += 1
        pl = rng.choice(json.loads(rng.choice(lines))["plans"])
        r0, cam, q = rng.randint(2208, 2230), {}, rng.randint(2192, 2200)
        while q < r0:
            cam[q] = rng.choice((CL, CR))
            q += rng.randint(2, 9)
        kick = 0 if pl["xs"][1] <= -79900 else 1
        try:
            tail = g.play(pl, r0, kick, cam)
        except RuntimeError as x:
            print("aim failed", x)
            continue
        if not tail:
            continue
        e = g.e[:F.BASE + F.SHIFT] + [int(v, 16) for v in tail]
        json.dump(dict(name=f"{which}_{seed}_{k}", head=F.BASE + F.SHIFT, plan=pl, r0=r0, kick=kick, cam=cam, polls=len(e), input=[f"{v:08x}" for v in e]), open(out / f"{which}_{seed}_{k}.json", "w"))
        k += 1
    print("made", k, "of", tried, which, flush=True)


def one(src, watch):
    import hashlib
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    j = json.load(open(src))
    e = [int(v, 16) for v in j["input"]]
    m, T, LV, t0 = N64(), sym("gGlobalTimer"), sym("gCurrLevelNum"), time.time()
    m.movie(e + [R] * 9000)
    levels, lv = [], None

    def look():
        nonlocal lv
        v = m.s16(LV)
        if v != lv:
            lv = v
            levels.append((v, m.vi, m.polls))
    while m.polls < len(e) - 20:
        m.frame()
        look()
    m.dma_log(True)
    first, odd, last, since, gaps, fb = None, {}, m.u32(T), m.vi, [], b""
    save0 = save = m.rdram(0x207700, 0x70)
    changed = None
    while first is None and m.polls < len(e) + 30 or first is not None and m.vi < first + watch:
        if first is None:
            fb = m.rdram(0x3B5000 + 640 * 158, 640 * 38)
        m.frame()
        look()
        for x in m.dma_log(True):
            if x[4]:
                q = odd.setdefault(x[7], [hex(x[1]), hex(x[2]), x[3] + 8, x[4], m.vi, 0])
                q[5] += 1
                first = first or m.vi
        save = m.rdram(0x207700, 0x70)
        if save != save0 and changed is None:
            changed = m.vi
        t = m.u32(T)
        if t != last:
            if first and m.vi - since > 5:
                gaps.append((m.vi - since, since))
            last, since = t, m.vi
    alive = m.vi - since < 40
    if first and not alive:
        gaps.append((m.vi - since, since))
    r = dict(name=j["name"], sound=m.u8(sym("gSoundMode")), derail=first, poll=len(e), pic=hashlib.md5(fb).hexdigest()[:8], alive=alive, gap=max(gaps)[0] if gaps else 0, gaps=gaps[:6], changed=changed,
             odd=list(odd.values())[:4], tasks=len(odd), levels=levels[:12], end_vi=m.vi, seconds=round(time.time() - t0))
    pathlib.Path(src).with_suffix(".txt").write_text("RESULT " + json.dumps(r))


def run(d, par, watch):
    todo, live = [p for p in sorted(pathlib.Path(d).glob("*.json"), key=lambda p: (int(p.stem.split("_")[2]), p.stem)) if not p.with_suffix(".txt").exists()], []
    while todo or live:
        live = [p for p in live if p.poll() is None]
        while todo and len(live) < par:
            live.append(subprocess.Popen([sys.executable, __file__, "one", str(todo.pop(0)), str(watch)], stdout=subprocess.DEVNULL))
        time.sleep(.5)


def show(d):
    c = collections.defaultdict(list)
    for p in sorted(pathlib.Path(d).glob("*.txt")):
        r = json.loads(p.read_text()[7:])
        c[r["name"].split("_")[0]].append(r)
        print(r["name"], "derail", r["derail"], "poll", r["poll"], "alive", r["alive"], "gap", r["gap"], "changed", r["changed"], "odd", [q[:4] for q in r["odd"][:2]], "levels", r["levels"], "s", r["seconds"])
    for k, v in c.items():
        print(k, "runs", len(v), "derails", sum(r["derail"] is not None for r in v), "alive", sum(bool(r["alive"] and r["derail"]) for r in v), "save block changed", sum(r["changed"] is not None for r in v))


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "make":
        make(a[2], int(a[3]), int(a[4]), a[5])
    elif a[1] == "one":
        one(a[2], int(a[3]))
    elif a[1] == "run":
        run(a[2], int(a[3]), int(a[4]) if len(a) > 4 else 5000)
    else:
        show(a[2])
