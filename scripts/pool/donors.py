"""Donor sound memory: natural contents of the reverb ring, sample DMA slots and note buffers in VCUtM, headset mode. Plain build, input only after a
state load at movie poll 2190 (research sampling, not a claim about a run).
    python scripts/pool/donors.py <out.bin> <seconds> <seed>
Record: u32 seed-run, u32 vi, u32 ring position, u32 kind, then RDRAM 0x1D7000-0x1F1000."""
import json, pathlib, pickle, random, struct, sys, time
R0 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R0)); sys.path.insert(0, str(R0.parent / "search"))
import m64lib
from n64 import *
LO, N = 0x1D7000, 0x1A000
out, secs, seed = open(sys.argv[1], "wb"), float(sys.argv[2]), int(sys.argv[3])
r, m = random.Random(seed), N64()
state, _ = pickle.loads((ROOT / "runs/mov_cache/vc_2190.pkl").read_bytes())
tails = [json.loads(l)["tail"] for l in open(ROOT / "runs/rsp_vc_all.jsonl")]
RP = sym("gSynthesisReverb") + 8
got = []
def hook(pc):
    d, _ = m.rsp_mem()
    if struct.unpack_from(">I", d, 0xFC0)[0] == 2: got.append(m.rdram(LO, N))
t0, run, n = time.time(), 0, 0
BT = [A, B, Z, CU, CD, CL, CR, R, A | Z, START, 0, 0, 0]
while time.time() - t0 < secs:
    m.load(state); m.on_cpu([], None); m.recompiler(cpu=True, rsp=True)
    kind = r.randrange(3); e = []
    if kind == 0: e = [int(v, 16) for v in r.choice(tails)]                       # natural trigger input, some polls replaced
    if kind == 0:
        for _ in range(r.randrange(0, 6)): e[r.randrange(len(e))] = pad(r.choice(BT), r.randint(-80, 80), r.randint(-80, 80))
    e += [0] * 0
    while len(e) < 170:                                                          # random play: held stick, tapped buttons
        x, y, b, k = r.randint(-80, 80), r.randint(-80, 80), r.choice(BT), r.randint(1, 12)
        e += [pad(b if i % r.choice((1, 2, 3)) == 0 else 0, x, y) for i in range(k)]
    m.movie(m64lib.headset()[:2249] + e)
    m.frame(r.randint(20, 60))
    m.recompiler(cpu=False, rsp=True); m.on_cpu([sym("osSpTaskStartGo")], hook)
    for i in range(24):
        got.clear(); m.frame(r.randint(1, 7))
        if got:
            out.write(struct.pack("<4I", run, m.vi, m.u32(RP), kind) + got[-1]); n += 1
    run += 1
print("runs", run, "records", n)
