"""RESEARCH ONLY (forced RDRAM writes, L2). One raw aligned write per case, then no input at all.

    python scripts/pay_targets.py [case ...]     (no argument: all cases, 5 processes at a time)
Results: runs/pay_targets.jsonl. Raw = RDRAM only, cache untouched (see pay_lib).
"""
import json
import subprocess
import sys
from pay_lib import *

W = 0x8033B250          # {D_80339EE0, sDelayedWarpOp, sDelayedWarpTimer, sSourceWarpNodeId}
WD = 0x8033B248         # sWarpDest
CR = 0x8032DDD0         # {gCurrCreditsEntry, D_8032CE74}
SEQ = sym("sCreditsSequence")
MID = sym("update_camera")   # reached once per frame inside play_mode_normal, after warp_area()

CASES = {  # name: (when, [(address, value64)...], VIs to watch)
    "control": ("vi", [], 3000),
    "op17": ("vi", [(W, 0x0000_0017_0001_0000)], 20000),
    "op17_junk": ("vi", [(W, 0xDEAD_0017_0001_BEEF)], 3000),
    "op17_t255": ("vi", [(W, 0xFFFF_0017_00FF_FFFF)], 3000),
    "op15": ("vi", [(W, 0x0000_0015_0001_0000)], 3000),
    "op18": ("vi", [(W, 0x0000_0018_0001_0000)], 1500),
    "act1909": ("vi", [(M + 8, 0x00001909)], 5000),
    "act1909_junk": ("vi", [(M + 8, 0xFFFFFFFF_00001909)], 5000),
    "act1918": ("vi", [(M + 8, 0x00001918)], 9000),
    "act1319": ("vi", [(M + 8, 0x00001319)], 2000),
    "act131a": ("vi", [(M + 8, 0x0000131A)], 3000),
    "warpdest_start": ("vi", [(WD, 0x011001F8_00000000)], 1500),
    "warpdest_mid": ("mid", [(WD, 0x011001F8_00000000)], 1500),
    "warpdest_mid_cred": ("mid", [(WD, 0x011001F8_00000000), (CR, SEQ << 32)], 3000),
    "warpdest_mid_bowser3": ("mid", [(WD, 0x0122010A_00000000)], 1500),
    "mode4_minus1": ("vi", [(0x8033B238, 0x0004_0000_0000_0000), (W, 0xFFFF_0000_0000_0000)], 3000),
    "cred_only": ("vi", [(CR, SEQ << 32)], 1500),
    "script_jump": ("vi", "script_jump", 3000),
    "curcmd_mid": ("mid", "curcmd", 3000),
}


def script_base(m):
    ram = m.rdram()
    i = ram.find(bytes.fromhex("180c000400114750001279b0180c0003"))
    assert i > 0 and ram.find(bytes.fromhex("180c000400114750001279b0180c0003"), i + 4) < 0
    return 0x80000000 + i


def special(m, name):
    if name == "script_jump":   # overwrite the running CALL_LOOP(1, lvl_init_or_update) with JUMP(script_L2)
        ram = m.rdram()
        pat = bytes.fromhex("12080001") + sym("lvl_init_or_update").to_bytes(4, "big")
        i = ram.find(pat)
        print("CALL_LOOP at", hex(i), "count", ram.count(pat), "aligned", i % 8 == 0)
        return [(0x80000000 + i, 0x05080000_15000238)] if i % 8 == 0 else [
            (0x80000000 + i - 4, int.from_bytes(ram[i - 4:i], "big") << 32 | 0x05080000),
            (0x80000000 + i + 4, 0x15000238 << 32 | int.from_bytes(ram[i + 8:i + 12], "big"))]
    base = script_base(m)
    print("segment 0x15 at", hex(base))
    return [(0x8038BE28, (base + 0x238) << 32 | int.from_bytes(rd(m, 0x8038BE2C, 4), "big"))]


def at(m, address, fn):
    """Run fn once when the CPU reaches address, then go back to the recompiler."""
    done = [0]

    def hook(pc):
        if not done[0]:
            done[0] = 1
            fn()
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu([address], hook)
    for _ in range(8):
        m.frame()
        if done[0]:
            break
    m.on_cpu([], None)
    m.recompiler(cpu=True, rsp=True)
    assert done[0]


def worker(name):
    when, writes, vis = CASES[name]
    m = castle(extra=60)
    if isinstance(writes, str):
        writes = special(m, writes)
    fn = lambda: [raw64(m, a, v) for a, v in writes]
    res = [resident(m, a) for a, _ in writes]
    if when == "vi":
        fn()
    else:
        at(m, MID, fn)
    ev = trace(m, vis, 1, show=None)
    end = obs(m)
    end["pc"] = f"{m.reg(32) & 0xFFFFFFFF:08x}"
    print("RESULT" + json.dumps(dict(case=name, writes=[(f"{a:08x}", f"{v:016x}") for a, v in writes],
                                     resident_at_vi=res, events=ev, end=end)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(sys.argv[2])
        sys.exit()
    names = sys.argv[1:] or list(CASES)
    out = open(ROOT / "runs/pay_targets.jsonl", "a")
    while names:
        batch, names = names[:5], names[5:]
        ps = [(n, subprocess.Popen([sys.executable, __file__, "--worker", n], stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)) for n in batch]
        for n, p in ps:
            o, e = p.communicate(timeout=500)
            r = [x for x in o.splitlines() if x.startswith("RESULT")]
            print("=" * 5, n, *[x for x in o.splitlines() if not x.startswith("RESULT")])
            if not r:
                print("FAILED", p.returncode, e[-600:])
                continue
            r = json.loads(r[0][6:])
            out.write(json.dumps(r) + "\n")
            out.flush()
            print(r["writes"], "resident", r["resident_at_vi"])
            for v in r["events"][:14] + (["..."] + r["events"][-3:] if len(r["events"]) > 17 else r["events"][14:]):
                print("  ", v if isinstance(v, str) else " ".join(f"{k}={x}" for k, x in v.items()))
            print("   END", " ".join(f"{k}={x}" for k, x in r["end"].items()), flush=True)
