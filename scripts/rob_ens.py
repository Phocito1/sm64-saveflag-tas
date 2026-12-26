"""S-03 step 3: distribution of the first derailed task when only the emulator's timing model is changed a little. From POWER-ON, input only (knobs are research only).
    python scripts/rob_ens.py <jobs.jsonl> <log.jsonl> <seconds> <parallel>      resumable; job: {"name", "file" or "tail", "setup", "build", "watch"}"""
import json
import pathlib
import subprocess
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
if sys.argv[1] == "one":
    import hashlib
    from rob_lib import console, sym, HEAD, R
    import m64lib
    j = json.loads(sys.stdin.read())
    q = json.load(open(ROOT / j["file"])) if "file" in j else j
    e = m64lib.headset()[:HEAD] + [int(v, 16) for v in q["tail"]]
    t0, m, T = time.time(), console(j["setup"], j.get("build", "rob"), log=False), sym("gGlobalTimer")
    m.movie(e + [R] * 9000)
    while m.polls < len(e) - 16:
        m.frame()
    m.dma_log(True)
    save, first, bad, wr, end, pic, last, since, stops, watch = m.rdram(0x207700, 0x30), None, {}, [], None, None, 0, m.vi, [], j.get("watch", 6)
    while first is None and m.polls < len(e) + 14 or first is not None and m.vi < first + watch:
        if first is None:
            fb = m.rdram(0x3B5000 + 640 * 158, 640 * 38)
        m.frame()
        for x in m.dma_log(True):
            if x[4] and x[7] not in bad:
                bad[x[7]] = len(bad)
                if first is None:
                    first, end, pic, poll = m.vi, x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0, hashlib.md5(fb).hexdigest()[:8], m.polls
            if x[0] and x[7] in bad and len(wr) < 40:
                wr.append((hex(x[1]), x[3] + 8, x[4], bad[x[7]]))
        t = m.u32(T)
        if t != last:
            if m.vi - since > 10 and first:
                stops.append(m.vi - since)
            last, since = t, m.vi
        if first and watch > 900 and m.vi > first + 700 and m.vi - since < 5 and t > 2700:
            break
    now = m.rdram(0x207700, 0x30)
    print(json.dumps(dict(name=j["name"], setup=j["setup"], build=j.get("build", "rob"), derail=first, poll=poll if first else None, end=end and hex(end), pic=pic, first=[w[:3] for w in wr if w[3] == 0][:3], tasks=len(bad), wr=wr[:12],
                          changed=now != save, flags=now[8:12].hex(), block=now.hex(), stops=stops, still=m.vi - since, vi=m.vi, watch=watch, s=round(time.time() - t0, 1))))
else:
    log = pathlib.Path(sys.argv[2])
    key = lambda q: (q["name"], q["setup"], q.get("build", "rob"), q.get("watch", 6))
    done = {key(json.loads(l)) for l in open(log)} if log.exists() else set()
    todo = [j for j in map(json.loads, open(sys.argv[1])) if key(j) not in done]
    t0, run = time.time(), []
    while run or todo and time.time() - t0 < float(sys.argv[3]):
        while todo and len(run) < int(sys.argv[4]) and time.time() - t0 < float(sys.argv[3]):
            j = todo.pop(0)
            p = subprocess.Popen([sys.executable, __file__, "one"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            p.stdin.write(json.dumps(j))
            p.stdin.close()
            run.append((p, j))
        time.sleep(.3)
        for q in list(run):
            if q[0].poll() is not None:
                run.remove(q)
                o = [l for l in q[0].stdout.read().splitlines() if l.startswith("{")]
                with open(log, "a") as f:
                    f.write((o[-1] if o else json.dumps(dict(q[1], tail=None, watch=q[1].get("watch", 6), error=q[0].stderr.read()[-300:]))) + "\n")
    print("left", len(todo))
