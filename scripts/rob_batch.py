"""S-03 step 3: many tails in one setup, each from this setup's own state at poll 2248 (L2, head_<setup>.state of rob_steer.py) instead of power-on.
    python scripts/rob_batch.py <setup> <tails.jsonl> <out.jsonl> [watch VIs after the first odd DMA, default 6]    resumable
A few are compared with power-on runs (rob_ens.py) to see if the state changes the result."""
import hashlib
import json
import pathlib
import pickle
import sys
from rob_lib import console, sym, HEAD, R
import m64lib

setup, src, out, watch = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 6
m, T, head = console(setup, log=False), sym("gGlobalTimer"), m64lib.headset()[:HEAD]
hs = pathlib.Path(f"runs/rob/head_{setup.replace(':', '_').replace('=', '')}.state")
if hs.exists():
    base = pickle.loads(hs.read_bytes())
    m.frame()
else:
    m.movie(head + [R] * 100)
    while m.polls < HEAD - 1:
        m.frame()
    base = m.save()
    hs.write_bytes(pickle.dumps(base))
done = {json.loads(l)["name"] for l in open(out)} if out.exists() else set()
for j in map(json.loads, open(src)):
    name = j.get("name") or j["id"]
    if name in done:
        continue
    e = head + [int(v, 16) for v in j["tail"]]
    m.load(base)
    m.d.n64_rob_reset()
    m.movie(e + [R] * 9000)
    m.dma_log(True)
    save, first, bad, wr, end, pic, last, since, fb, v0 = m.rdram(0x207700, 0x30), None, {}, [], None, None, 0, m.vi, b"", m.vi
    while m.vi < v0 + 400 and first is None and m.polls < len(e) + 14 or first is not None and m.vi < first + watch:
        if first is None and m.polls > len(e) - 14:
            fb = m.rdram(0x3B5000 + 640 * 158, 640 * 38)
        m.frame()
        for x in m.dma_log(True):
            if x[4] and x[7] not in bad:
                bad[x[7]] = len(bad)
                if first is None:
                    first, end, pic = m.vi, x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0, hashlib.md5(fb).hexdigest()[:8]
            if x[0] and x[7] in bad and len(wr) < 40:
                wr.append((hex(x[1]), x[3] + 8, x[4], bad[x[7]]))
        t = m.u32(T)
        if t != last:
            last, since = t, m.vi
    now = m.rdram(0x207700, 0x30)
    r = dict(name=name, setup=setup, state=True, derail=first, end=end and hex(end), pic=pic, first=[w[:3] for w in wr if w[3] == 0][:3], tasks=len(bad), wr=wr[:12], changed=now != save, flags=now[8:12].hex(), block=now.hex(), still=m.vi - since)
    with open(out, "a") as f:
        f.write(json.dumps(r) + "\n")
print("RESULT", setup, "done")
