"""S-05 debug (states used, L2): which instruction stops the game after leg 1.   python scripts/su_fault.py <plans.jsonl> <line>[,line..]"""
import bisect
import json
import sys
from su_gen import Gen2
from n64 import sym, symbols

names = sorted((v, k) for k, v in symbols().items() if 0x80200000 <= v < 0x80400000)
keys = [v for v, _ in names]


def name(a):
    i = bisect.bisect_right(keys, a) - 1
    return f"{a:08x} {names[i][1]}+{a - names[i][0]:x}"


J = [json.loads(s) for s in open(sys.argv[1])]
g = Gen2()
for n in map(int, sys.argv[2].split(",")):
    pl = J[n]["plans"][0]
    g.prefix(pl, 2222)
    m = g.t.m
    try:
        tail = g.branch(pl, 0)
        print(n, "ok", tail and len(tail), "poll", g.poll(), g.q)
        for i in range(8):
            g.go(0x10)
        print("   later", g.q)
    except RuntimeError as e:
        th = m.u32(sym("__osFaultedThread"))
        print(n, pl["p"], round(pl["v"]), pl["yaw1"], "stopped at", g.poll(), g.q.pos, "yaw", g.q.yaw)
        if th:
            c = th + 0x20
            print("  pc", name(m.u32(th + 0x11C)), "ra", name(m.u32(th + 0x104)), f"cause {m.u32(th + 0x120):08x} bad {m.u32(th + 0x124):08x} fpcsr {m.u32(th + 0x12C):08x}",
                  "f:", [f"{m.f32(th + 0x130 + 8 * i + 4):.4g}/{m.f32(th + 0x130 + 8 * i):.4g}" for i in range(16)])
