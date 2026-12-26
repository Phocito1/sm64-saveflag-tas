"""RESEARCH ONLY (forced audio command list, L2). The real RSP microcode does the write, so cache behaviour is real.
The first three commands of one audio command list are replaced in RDRAM just before the task starts.

    python scripts/pay_rsp.py            24 start times x 3 payloads, 4 processes
Payload "inline": SETBUFF, SAVEBUFF 0x33B250, and the 8 data bytes sitting in the command list itself.
Payload "copy": SETBUFF, LOADBUFF <existing RDRAM block>, SAVEBUFF 0x33B250. No data has to be supplied.
"""
import json
import subprocess
import sys
from pay_lib import *

TARGET = 0x33B250
START = sym("osSpTaskStartGo")
SEQ = sym("sCreditsSequence")


def inline(op):
    return [0x08000000_00000008 | ((0x380 + 16 - 0x5C0) & 0xFFFF) << 16, 0x06000000_00000000 | TARGET, op << 32 | 1 << 16]


def copy(src):
    return [0x08000000_00000008, 0x04000000_00000000 | src, 0x06000000_00000000 | TARGET]


PAYLOADS = {"inline17": inline(0x17), "inline15": inline(0x15), "copy132c58": copy(0x132C58)}


def script_cmd(m):
    p = m.u32(0x8038BE28)   # sCurrentCmd (level_script.o .bss, from the disassembly of level_script_execute)
    return m.read(p, 12).hex() if 0x80000000 <= p < 0x80400000 else "?"


def run(m, payload, vis):
    info = {}

    def hook(pc):
        task = m.reg(4) & 0xFFFFFFFF
        if "vi" in info or m.u32(task) != 2:
            return
        data = m.u32(task + 0x30)
        info.update(vi=m.vi, resident=resident(m, 0x80000000 + TARGET), list=f"{data:08x}", size=m.u32(task + 0x34))
        for i, v in enumerate(payload):
            raw64(m, (data & 0x7FFFFF) + 8 * i, v)
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu([START], hook)
    m.dma_log(True)
    log = []
    for _ in range(4):
        m.frame()
        log += m.dma_log(True)
    info["dma"] = [f"{e[1]:06x}<{e[2]:03x}+{e[3] + 8:x}" for e in log if e[0] and e[1] <= TARGET < e[1] + e[3] + 8]
    info["rdram"] = rd(m, TARGET, 8).hex()
    m.on_cpu([], None)
    m.recompiler(cpu=True, rsp=True)
    for i in range(vis):
        m.frame()
        if "op" not in info and m.s16(sym("sCurrPlayMode")) == 4:
            info["op"] = m.vi - info["vi"]
        a = m.u32(M + 0xC)
        if a == 0x1918 and "peach" not in info:
            info["peach"] = m.vi - info["vi"]
        c = script_cmd(m)
        if c == "03040001050800000e000044" and "the_end" not in info:
            info["the_end"] = m.vi - info["vi"]
        if "peach" in info or "the_end" in info:
            break
    info["cred"] = f"{m.u32(sym('gCurrCreditsEntry')):08x}"
    return info


def worker(first, last):
    m = castle(extra=first)
    out = []
    for w in range(first, last + 1):
        s = m.save()
        for name, p in PAYLOADS.items():
            m.load(s)
            out.append(dict(wait=w, payload=name, **run(m, p, 700)))
        m.load(s)
        m.frame()
    print("RESULT" + json.dumps(out))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(int(sys.argv[2]), int(sys.argv[3]))
        sys.exit()
    ps = [subprocess.Popen([sys.executable, __file__, "--worker", str(a), str(a + 5)], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True) for a in (30, 36, 42, 48)]
    rows = []
    for p in ps:
        o, e = p.communicate(timeout=500)
        r = [x for x in o.splitlines() if x.startswith("RESULT")]
        if r:
            rows += json.loads(r[0][6:])
        else:
            print("FAILED", e[-600:])
    json.dump(rows, open(ROOT / "runs/pay_rsp.json", "w"))
    for name in PAYLOADS:
        rs = [r for r in rows if r["payload"] == name]
        ok = [r for r in rs if "peach" in r or "the_end" in r]
        print(name, "ending reached", len(ok), "of", len(rs), "| line resident at task start",
              sum(r.get("resident", 0) for r in rs), "| VIs to play mode 4:", sorted({r.get("op") for r in ok}),
              "to ending:", sorted({r.get("peach", r.get("the_end")) for r in ok}))
        for r in rs[:2] + [r for r in rs if r not in ok][:4]:
            print("   ", r)
