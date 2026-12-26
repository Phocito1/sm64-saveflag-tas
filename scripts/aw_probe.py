"""S-04: like aw_search.py but plays a given list and logs everything, also tries that lose the write. From a save state (L2).
    python scripts/aw_probe.py <jobs.jsonl> <out.jsonl> <from poll> <part> <parts>
A job: {"name": .., "base": movie, "set": {poll: entry}} or {"name": .., "tail": [entries from index 2249]}. Resumable."""
import json
import pathlib
import sys
import rsp_vk  # noqa: F401
import m64lib
from aw_model import begin, odd
from aw_run import entries, md, HEAD, R
from check import Sim
from n64 import N64, sym
from pair_model import simulate
jobs, out, P0, part, parts = sys.argv[1], pathlib.Path(sys.argv[2] + "." + sys.argv[4]), *map(int, sys.argv[3:6])
done = {json.loads(l)["name"] for l in open(out)} if out.exists() else set()
todo = [j for i, j in enumerate(map(json.loads, open(jobs))) if i % parts == part and j["name"] not in done]
head = m64lib.headset()[:HEAD]


def full(j):
    return head + [int(v, 16) for v in j["tail"]] + [R] * 3000 if "tail" in j else entries(j) + [0] * 3000


m, sim, AT, T = N64(), Sim(), sym("gAudioTask"), sym("gGlobalTimer")
m.movie(full(todo[0]))
while m.polls < P0:
    m.frame()
state, f = m.save(), open(out, "a")
FB = 0x3B5000 + 640 * 158
for j in todo:
    e = full(j)
    m.load(state)
    m.movie(e)
    m.dma_log(True)
    r, k, s, n0 = dict(name=j["name"], set=j.get("set"), derail=None), None, None, None
    stop = len(j["tail"]) + HEAD + 4 if "tail" in j else 2314
    while m.polls < stop:
        if m.polls >= 2300:
            ost = m.read(m.u32(AT), 0x50)
            s = dict(ram=m.rdram(), dmem=m.rsp_mem(), ost=ost, lst=(int.from_bytes(ost[48:52], "big") & 0xFFFFFF, int.from_bytes(ost[52:56], "big")))
            if k is None:
                r["ends"] = (r.get("ends", []) + [hex(sum(s["lst"]))])[-3:]
        m.frame()
        lg = m.dma_log(True)
        new = [x for x in lg if x[4]]
        if new and k is None:
            k = new[0][7]
            i = next(i for i, x in enumerate(lg) if x[4])
            r.update(derail=m.vi, poll=m.polls, read=hex(new[0][1]), pic=md(s["ram"][FB:FB + 640 * 38]), w=[[hex(x[1]), x[3] + 8, x[4]] for x in lg[i:] if x[0] and x[7] == k][:3], flags=f"{m.u32(0x80207708):08x}")
            new = [x for x in new if x[7] != k]
        if new:
            ram, d, im = begin(s)
            lg2 = simulate(sim, ram, d, im, 200000)
            z = odd(lg2)
            r["second"] = dict(why=sim.why, read=[hex(x[1]) for x in z if not x[0]][:3], w=[hex(x[1]) for x in z if x[0]][:4], hot=ram[0x1DB5B0:0x1DB5B8].hex() + " " + ram[0x1DB5D0:0x1DB5D4].hex() + " " + ram[0x1DB980:0x1DB984].hex(), end=hex(sum(s["lst"])))
            if r["flags"][-2:] and int(r["flags"], 16) & 0xA0 and sim.why == "BREAK":
                t1, v1 = m.u32(T), m.vi
                while m.vi < v1 + 260:
                    m.frame()
                r["alive"] = m.u32(T) - t1
            break
        if k is not None and m.vi > r["derail"] + 6:
            break
    if k is None:
        g = m.rdram(0x1DB5B0, 8)
        r["echo"] = g.hex()
    f.write(json.dumps(r) + "\n")
    f.flush()
